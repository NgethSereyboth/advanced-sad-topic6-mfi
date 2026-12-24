/* ==========================================================================
   MFI REST API Client (/api/v1/mfi/*)
   Sends X-User-Role, X-User-Id, Idempotency-Key, X-Device-Signature
   Includes deterministic local sandbox fallback only when backend is unreachable
   ========================================================================== */
(function (global) {
  'use strict';

  const ROLE_USERS = {
    'Field Credit Officer': 'usr-fco-01',
    'Branch Underwriter': 'usr-uw-02',
    'Risk & Credit Committee': 'usr-rcc-03',
    'Finance / Treasury': 'usr-fin-04',
    'Central Bank Auditor': 'usr-aud-05'
  };

  const state = {
    role: 'Field Credit Officer',
    userId: ROLE_USERS['Field Credit Officer'],
    apiBase: '/api/v1/mfi',
    usingFallback: false
  };

  function setActiveRole(role) {
    state.role = role;
    state.userId = ROLE_USERS[role] || 'usr-fco-01';
    return { role: state.role, userId: state.userId };
  }

  function getActiveActor() {
    return { role: state.role, userId: state.userId };
  }

  // --------------------------------------------------------------------------
  // Local Sandbox Fallback (used ONLY if FastAPI backend is not running)
  // --------------------------------------------------------------------------
  function createInitialSandbox() {
    return {
      strategy: {
        activeStrategy: 'StandardDTI',
        version: 'v1.0',
        maxDti: 40
      },
      seenIdempotencyKeys: {},
      loans: [
        {
          loanId: 'LN-2026-1001',
          borrowerName: 'Dara Sok',
          groupId: 'GRP-KAMPONG-01',
          groupQuorum: '4/3',
          principal: 950,
          termMonths: 12,
          monthlyIncome: 380,
          monthlyDebt: 30,
          dtiPercent: 30.8,
          strategyUsed: 'StandardDTI (v1.0)',
          makerId: 'usr-fco-01',
          checkerId: 'usr-uw-02',
          status: 'DISBURSED',
          disbursedAmount: 950,
          paidAmount: 0,
          remainingBalance: 950,
          scheduleType: 'declining',
          schedule: buildAmortizationSchedule(950, 12, 'declining')
        }
      ],
      repayments: [],
      reconBatches: [],
      auditLogs: []
    };
  }

  function buildAmortizationSchedule(principal, termMonths, scheduleType) {
    const rows = [];
    const annualRate = 0.14;
    const monthlyRate = annualRate / 12;
    let balance = principal;
    const start = new Date('2026-02-01T00:00:00Z');

    for (let i = 1; i <= termMonths; i += 1) {
      const due = new Date(start);
      due.setUTCMonth(start.getUTCMonth() + i);
      const dueDate = due.toISOString().slice(0, 10);

      let prinPart = 0;
      let intPart = 0;

      if (scheduleType === 'flat') {
        prinPart = principal / termMonths;
        intPart = principal * monthlyRate;
      } else if (scheduleType === 'seasonal') {
        intPart = balance * monthlyRate;
        const isHarvest = i === Math.ceil(termMonths / 2) || i === termMonths;
        prinPart = isHarvest ? principal / 2 : 0;
      } else {
        // declining balance
        const pmt =
          (principal * (monthlyRate * Math.pow(1 + monthlyRate, termMonths))) /
          (Math.pow(1 + monthlyRate, termMonths) - 1);
        intPart = balance * monthlyRate;
        prinPart = pmt - intPart;
      }

      if (i === termMonths) {
        prinPart = balance;
      }
      balance = Math.max(0, balance - prinPart);
      const total = prinPart + intPart;

      rows.push({
        installment: i,
        dueDate,
        principal: Number(prinPart.toFixed(2)),
        interest: Number(intPart.toFixed(2)),
        totalPayment: Number(total.toFixed(2)),
        remainingBalance: Number(balance.toFixed(2))
      });
    }
    return rows;
  }

  let sandbox = createInitialSandbox();

  async function appendSandboxAudit(action, entity, details) {
    const seq = sandbox.auditLogs.length + 1;
    const prevHash = seq === 1 ? '0'.repeat(64) : sandbox.auditLogs[sandbox.auditLogs.length - 1].recordHash;
    const timestamp = new Date().toISOString();
    const body = `${seq}|${timestamp}|${state.role}|${state.userId}|${action}|${entity}|${details}|${prevHash}`;
    const recordHash = await global.MfiOfflineDB.sha256Hex(body);
    sandbox.auditLogs.push({
      seq,
      timestamp,
      actorRole: state.role,
      actorId: state.userId,
      action,
      entity,
      details,
      prevHash,
      recordHash,
      tampered: false
    });
  }

  // Seed initial audit row asynchronously
  appendSandboxAudit('GENESIS_INIT', 'SYSTEM', 'MFI Ledger Initialized (StandardDTI v1.0)');

  function computeDti(income, debt, principal, termMonths, strategyName) {
    const estMonthly = (principal / termMonths) * 1.07;
    let dti = ((debt + estMonthly) / Math.max(1, income)) * 100;
    if (strategyName === 'GroupGuaranteeDTI') dti = Math.max(0, dti - 4.5);
    if (strategyName === 'SeasonalCashFlowDTI') dti = Math.max(0, dti - 6.0);
    return Number(dti.toFixed(1));
  }

  async function handleSandbox(method, path, body, headers) {
    state.usingFallback = true;
    const idemKey = headers['Idempotency-Key'];

    if (method === 'POST' && path === '/sync/events') {
      const events = (body && body.events) || [];
      let created = 0;
      let duplicates = 0;
      const results = [];

      for (const ev of events) {
        if (sandbox.seenIdempotencyKeys[ev.idempotencyKey]) {
          duplicates += 1;
          results.push({ idempotencyKey: ev.idempotencyKey, status: 'DUPLICATE_IGNORED' });
          continue;
        }
        sandbox.seenIdempotencyKeys[ev.idempotencyKey] = true;
        created += 1;

        if (ev.eventType === 'LOAN_ORIGINATION') {
          const p = ev.payload;
          const loanId = `LN-2026-${1001 + sandbox.loans.length}`;
          const dti = computeDti(p.monthlyIncome, p.monthlyDebt, p.loanAmount, p.termMonths, sandbox.strategy.activeStrategy);
          sandbox.loans.unshift({
            loanId,
            borrowerName: p.fullName,
            groupId: p.groupId,
            groupQuorum: p.groupQuorum || '4/3',
            principal: Number(p.loanAmount),
            termMonths: Number(p.termMonths),
            monthlyIncome: Number(p.monthlyIncome),
            monthlyDebt: Number(p.monthlyDebt),
            dtiPercent: dti,
            strategyUsed: `${sandbox.strategy.activeStrategy} (${sandbox.strategy.version})`,
            makerId: ev.actorUserId || state.userId,
            checkerId: null,
            status: 'PENDING_APPROVAL',
            disbursedAmount: 0,
            paidAmount: 0,
            remainingBalance: 0,
            scheduleType: 'declining',
            schedule: []
          });
          await appendSandboxAudit('SYNC_LOAN_ORIGINATION', loanId, `Maker=${ev.actorUserId}, PhotoSHA=${(p.photoSha256 || '').slice(0, 12)}`);
        } else if (ev.eventType === 'REPAYMENT_CAPTURE') {
          const p = ev.payload;
          sandbox.repayments.push({
            id: `PAY-${sandbox.repayments.length + 1}`,
            loanId: p.loanId,
            installment: Number(p.installment),
            amount: Number(p.amount),
            method: p.method,
            receiptRef: p.receiptRef,
            reconciled: false
          });
          await appendSandboxAudit('SYNC_REPAYMENT', p.loanId, `Receipt=${p.receiptRef}, Amount=${p.amount}`);
        }
        results.push({ idempotencyKey: ev.idempotencyKey, status: 'SYNCED' });
      }
      return { ok: true, status: 200, data: { created, duplicates, results } };
    }

    if (method === 'GET' && path === '/loans') {
      return { ok: true, status: 200, data: { loans: sandbox.loans, strategy: sandbox.strategy } };
    }

    if (method === 'PUT' && path === '/strategies/active') {
      const name = body.strategy || 'StandardDTI';
      const map = {
        StandardDTI: { activeStrategy: 'StandardDTI', version: 'v1.0', maxDti: 40 },
        GroupGuaranteeDTI: { activeStrategy: 'GroupGuaranteeDTI', version: 'v2.1', maxDti: 48 },
        SeasonalCashFlowDTI: { activeStrategy: 'SeasonalCashFlowDTI', version: 'v3.0', maxDti: 52 }
      };
      sandbox.strategy = map[name] || map.StandardDTI;
      await appendSandboxAudit('STRATEGY_HOT_SWAP', 'SCORING_ENGINE', `${sandbox.strategy.activeStrategy} (${sandbox.strategy.version})`);
      return { ok: true, status: 200, data: sandbox.strategy };
    }

    if (method === 'POST' && path === '/underwriting/score') {
      const loan = sandbox.loans.find((l) => l.loanId === body.loanId);
      if (!loan) return { ok: false, status: 404, data: { detail: 'Loan not found' } };
      loan.dtiPercent = computeDti(loan.monthlyIncome, loan.monthlyDebt, loan.principal, loan.termMonths, sandbox.strategy.activeStrategy);
      loan.strategyUsed = `${sandbox.strategy.activeStrategy} (${sandbox.strategy.version})`;
      await appendSandboxAudit('DTI_RESCORE', loan.loanId, `DTI=${loan.dtiPercent}%, Strategy=${loan.strategyUsed}`);
      return { ok: true, status: 200, data: { loan } };
    }

    if (method === 'POST' && path === '/underwriting/approve') {
      const loan = sandbox.loans.find((l) => l.loanId === body.loanId);
      if (!loan) return { ok: false, status: 404, data: { detail: 'Loan not found' } };
      if (loan.makerId === state.userId) {
        await appendSandboxAudit('SOD_VIOLATION_BLOCKED', loan.loanId, `Attempted self-approval by ${state.userId}`);
        return {
          ok: false,
          status: 403,
          data: {
            detail: `HTTP 403 Segregation of Duties Violation: Maker (${loan.makerId}) cannot approve own loan as Checker (${state.userId}). Switch role to Branch Underwriter or Risk & Credit Committee.`
          }
        };
      }
      loan.checkerId = state.userId;
      loan.status = body.decision === 'DECLINED' ? 'DECLINED' : 'APPROVED';
      await appendSandboxAudit(`LOAN_${loan.status}`, loan.loanId, `Checker=${state.userId}`);
      return { ok: true, status: 200, data: { loan } };
    }

    const disburseMatch = path.match(/^\/loans\/([^/]+)\/disburse$/);
    if (method === 'POST' && disburseMatch) {
      const loanId = disburseMatch[1];
      const loan = sandbox.loans.find((l) => l.loanId === loanId);
      if (!loan) return { ok: false, status: 404, data: { detail: 'Loan not found' } };
      if (loan.status !== 'APPROVED') {
        return { ok: false, status: 400, data: { detail: 'Loan must be APPROVED by Checker before disbursement.' } };
      }
      const scheduleType = (body && body.scheduleType) || 'declining';
      loan.status = 'DISBURSED';
      loan.disbursedAmount = loan.principal;
      loan.remainingBalance = loan.principal;
      loan.scheduleType = scheduleType;
      loan.schedule = buildAmortizationSchedule(loan.principal, loan.termMonths, scheduleType);
      await appendSandboxAudit('LOAN_DISBURSED', loan.loanId, `Schedule=${scheduleType}, Principal=${loan.principal}`);
      return { ok: true, status: 200, data: { loan } };
    }

    if (method === 'POST' && path === '/repayments/capture') {
      if (idemKey && sandbox.seenIdempotencyKeys[idemKey]) {
        return { ok: true, status: 200, data: { duplicate: true } };
      }
      if (idemKey) sandbox.seenIdempotencyKeys[idemKey] = true;
      sandbox.repayments.push({
        id: `PAY-${sandbox.repayments.length + 1}`,
        loanId: body.loanId,
        installment: Number(body.installment),
        amount: Number(body.amount),
        method: body.method,
        receiptRef: body.receiptRef,
        reconciled: false
      });
      await appendSandboxAudit('REPAYMENT_CAPTURED', body.loanId, `Receipt=${body.receiptRef}, Amount=${body.amount}`);
      return { ok: true, status: 200, data: { captured: true } };
    }

    if (method === 'POST' && path === '/repayments/reconcile') {
      const pending = sandbox.repayments.filter((r) => !r.reconciled);
      for (const pay of pending) {
        const loan = sandbox.loans.find((l) => l.loanId === pay.loanId);
        const schedRow = loan && loan.schedule ? loan.schedule.find((s) => s.installment === pay.installment) : null;
        const expected = schedRow ? schedRow.totalPayment : pay.amount;
        const variance = Number((pay.amount - expected).toFixed(2));
        const status = Math.abs(variance) <= 0.05 ? 'Matched' : 'Discrepancy';

        if (loan && status === 'Matched') {
          loan.paidAmount = Number((loan.paidAmount + pay.amount).toFixed(2));
          loan.remainingBalance = Math.max(0, Number((loan.remainingBalance - pay.amount).toFixed(2)));
        }
        pay.reconciled = true;
        sandbox.reconBatches.unshift({
          batchId: `RECON-${sandbox.reconBatches.length + 1}`,
          receiptRef: pay.receiptRef,
          loanId: pay.loanId,
          expected,
          received: pay.amount,
          variance,
          status
        });
      }
      await appendSandboxAudit('AUTO_RECON_BATCH', 'RECON_ENGINE', `Processed=${pending.length} receipts`);
      return { ok: true, status: 200, data: { batches: sandbox.reconBatches, loans: sandbox.loans } };
    }

    if (method === 'GET' && path === '/repayments/batches') {
      return { ok: true, status: 200, data: { batches: sandbox.reconBatches } };
    }

    if (method === 'GET' && path === '/audit/logs') {
      return { ok: true, status: 200, data: { logs: sandbox.auditLogs } };
    }

    if (method === 'GET' && path === '/audit/verify') {
      for (let i = 0; i < sandbox.auditLogs.length; i += 1) {
        const row = sandbox.auditLogs[i];
        const expectedPrev = i === 0 ? '0'.repeat(64) : sandbox.auditLogs[i - 1].recordHash;
        const bodyStr = `${row.seq}|${row.timestamp}|${row.actorRole}|${row.actorId}|${row.action}|${row.entity}|${row.details}|${row.prevHash}`;
        const recomputed = await global.MfiOfflineDB.sha256Hex(bodyStr);
        if (row.prevHash !== expectedPrev || row.recordHash !== recomputed || row.tampered) {
          return {
            ok: true,
            status: 200,
            data: { valid: false, brokenSeq: row.seq, message: `Tamper detected at Seq #${row.seq}: hash mismatch.` }
          };
        }
      }
      return {
        ok: true,
        status: 200,
        data: { valid: true, brokenSeq: null, message: `Hash chain verified across ${sandbox.auditLogs.length} immutable records.` }
      };
    }

    if (method === 'POST' && path === '/audit/tamper') {
      if (sandbox.auditLogs.length > 0) {
        const target = sandbox.auditLogs[0];
        target.details = `${target.details} [TAMPERED_AMOUNT=99999]`;
        target.tampered = true;
      }
      return { ok: true, status: 200, data: { tampered: true } };
    }

    if (method === 'POST' && path === '/demo/reset') {
      sandbox = createInitialSandbox();
      await appendSandboxAudit('GENESIS_INIT', 'SYSTEM', 'Clean Demo State Restored');
      return { ok: true, status: 200, data: { reset: true } };
    }

    return { ok: false, status: 404, data: { detail: `Unknown endpoint ${path}` } };
  }

  // --------------------------------------------------------------------------
  // Primary Fetch Wrapper
  // --------------------------------------------------------------------------
  async function request(method, path, body, options = {}) {
    const idempotencyKey = options.idempotencyKey || global.MfiOfflineDB.uuidv4();
    const payloadHash = await global.MfiOfflineDB.sha256Hex(JSON.stringify(body || {}));
    const deviceSignature =
      options.deviceSignature || global.MfiOfflineDB.makeDeviceSignature(state.userId, idempotencyKey, payloadHash);

    const headers = {
      'Content-Type': 'application/json',
      'X-User-Role': state.role,
      'X-User-Id': state.userId,
      'Idempotency-Key': idempotencyKey,
      'X-Device-Signature': deviceSignature
    };

    try {
      const response = await global.fetch(`${state.apiBase}${path}`, {
        method,
        headers,
        body: body ? JSON.stringify(body) : undefined
      });

      const contentType = response.headers.get('content-type') || '';
      if (response.status === 404 && !contentType.includes('application/json')) {
        return handleSandbox(method, path, body, headers);
      }

      state.usingFallback = false;
      const data = contentType.includes('application/json') ? await response.json() : await response.text();
      return { ok: response.ok, status: response.status, data };
    } catch (_networkErr) {
      return handleSandbox(method, path, body, headers);
    }
  }

  global.MfiApi = {
    ROLE_USERS,
    setActiveRole,
    getActiveActor,
    isUsingFallback: () => state.usingFallback,
    syncEvents: (events, idempotencyKey) =>
      request('POST', '/sync/events', { events }, { idempotencyKey }),
    listLoans: () => request('GET', '/loans'),
    setActiveStrategy: (strategy) => request('PUT', '/strategies/active', { strategy }),
    scoreLoan: (loanId) => request('POST', '/underwriting/score', { loanId }),
    approveLoan: (loanId, decision) => request('POST', '/underwriting/approve', { loanId, decision }),
    disburseLoan: (loanId, scheduleType, idempotencyKey) =>
      request('POST', `/loans/${encodeURIComponent(loanId)}/disburse`, { scheduleType }, { idempotencyKey }),
    captureRepayment: (payload, idempotencyKey) =>
      request('POST', '/repayments/capture', payload, { idempotencyKey }),
    runReconciliation: () => request('POST', '/repayments/reconcile', {}),
    getReconBatches: () => request('GET', '/repayments/batches'),
    getAuditLogs: () => request('GET', '/audit/logs'),
    verifyAuditChain: () => request('GET', '/audit/verify'),
    simulateTamper: () => request('POST', '/audit/tamper', {}),
    restoreDemo: () => request('POST', '/demo/reset', {})
  };
})(window);
