/* ==========================================================================
   MFI REST API Client (/api/v1/mfi/*)
   Sends X-User-Role, X-User-Id, Idempotency-Key, X-Device-Signature
   Translates the UI camelCase payloads and response shapes to the FastAPI
   backend contract. Includes deterministic local sandbox fallback only when
   the backend is unreachable.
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
  // Payload / response adapters (UI camelCase <-> backend snake_case)
  // --------------------------------------------------------------------------
  function normalizeStrategy(row) {
    if (!row || typeof row !== 'object') return null;
    return Object.assign({}, row, {
      activeStrategy: row.strategy_id || row.activeStrategy || '',
      version: row.rule_version || row.version || ''
    });
  }

  const LOAN_STATUS = {
    synced: 'PENDING_SCORE',
    scored: 'PENDING_APPROVAL',
    pending: 'PENDING_APPROVAL',
    approved: 'APPROVED',
    active: 'DISBURSED',
    closed: 'CLOSED',
    rejected: 'DECLINED',
    declined: 'DECLINED',
    defaulted: 'DEFAULTED'
  };

  function mapLoanStatus(status) {
    const raw = String(status || '').toLowerCase();
    return LOAN_STATUS[raw] || raw.toUpperCase();
  }

  function normalizeLoan(loan, groupMap) {
    if (!loan || typeof loan !== 'object') return loan;
    if (loan.loanId) return loan;
    const score = loan.latest_score || null;
    const status = mapLoanStatus(loan.status);
    const schedule = Array.isArray(loan.schedule)
      ? loan.schedule.map((row) => ({
          installment: row.installment_no != null ? row.installment_no : row.installment,
          dueDate: row.due_date || row.dueDate || '',
          principal:
            row.principal_component != null ? row.principal_component : row.principal,
          interest:
            row.interest_component != null ? row.interest_component : row.interest,
          totalPayment:
            row.installment_amount != null ? row.installment_amount : row.totalPayment,
          remainingBalance:
            row.balance_after != null ? row.balance_after : row.remainingBalance
        }))
      : [];
    const strategyId = (score && score.strategy_id) || loan.strategy_id || '';
    const ruleVersion =
      score && score.rule_version != null
        ? score.rule_version
        : loan.strategy_rule_version != null
          ? loan.strategy_rule_version
          : '';
    const isDisbursed =
      Boolean(loan.disbursed_at) || status === 'DISBURSED' || status === 'CLOSED';
    return {
      loanId: loan.loan_id,
      borrowerId: loan.borrower_id,
      borrowerName: loan.borrower_name || loan.borrower_id || '',
      groupId: loan.group_id || '',
      groupQuorum: (groupMap && groupMap[loan.group_id]) || '',
      principal: Number(loan.principal_amount != null ? loan.principal_amount : 0),
      termMonths: Number(loan.term_months != null ? loan.term_months : 0),
      monthlyIncome: Number(
        loan.borrower_monthly_income != null ? loan.borrower_monthly_income : 0
      ),
      dtiPercent: score && score.dti_ratio != null ? Number(score.dti_ratio) : 0,
      verdict: score ? score.verdict : null,
      strategyUsed: strategyId
        ? `${strategyId}${ruleVersion !== '' ? ` (v${ruleVersion})` : ''}`
        : '',
      makerId: loan.maker_id || '',
      checkerId: loan.latest_approval ? loan.latest_approval.checker_id : null,
      status,
      disbursedAmount: isDisbursed ? Number(loan.principal_amount || 0) : 0,
      paidAmount: Number(loan.total_paid != null ? loan.total_paid : 0),
      remainingBalance: Number(
        loan.outstanding_balance != null ? loan.outstanding_balance : 0
      ),
      scheduleType: loan.repayment_type || 'declining',
      schedule,
      raw: loan
    };
  }

  function normalizeAuditRow(row) {
    if (!row || typeof row !== 'object' || row.seq != null) return row;
    const payload = row.payload != null ? row.payload : row.payload_json;
    let details;
    if (typeof payload === 'string') {
      details = payload;
    } else {
      try {
        details = JSON.stringify(payload);
      } catch (_err) {
        details = String(payload);
      }
    }
    const entity =
      row.entity_id != null
        ? `${row.entity_type || ''}${row.entity_type ? ':' : ''}${row.entity_id}`
        : row.entity_type || '';
    return {
      seq: row.audit_id,
      timestamp: row.created_at || '',
      actorRole: row.actor_role || '',
      actorId: row.actor_id || '',
      action: row.event_type || '',
      entity,
      details: details || '',
      prevHash: row.prev_hash || '',
      recordHash: row.event_hash || '',
      tampered: false
    };
  }

  function normalizeSyncEvent(ev) {
    const typeRaw = String(
      ev.event_type || ev.eventType || ev.type || ''
    ).toLowerCase();
    const p = ev.payload && typeof ev.payload === 'object' ? ev.payload : ev;
    const eventKey = ev.idempotency_key || ev.idempotencyKey;

    if (typeRaw === 'loan_origination') {
      const item = {
        event_type: 'loan_origination',
        idempotency_key: eventKey,
        borrower_id: p.borrower_id || p.borrowerId,
        group_id: p.group_id || p.groupId,
        principal_amount:
          p.principal_amount != null ? p.principal_amount : p.loanAmount,
        term_months: p.term_months != null ? p.term_months : p.termMonths,
        purpose: p.purpose
      };
      const rate =
        p.annual_interest_rate != null
          ? p.annual_interest_rate
          : p.annualInterestRate;
      if (rate != null) item.annual_interest_rate = rate;
      const sha =
        p.webp_sha256 || p.photo_sha256 || p.photoSha256 || p.webpSha256;
      if (sha) item.webp_sha256 = sha;
      const size =
        p.photo_size_bytes != null ? p.photo_size_bytes : p.photoSizeBytes;
      if (size != null && Number(size) > 0) item.size_bytes = Number(size);
      const uri = p.webp_uri || p.photo_uri || p.photoUri;
      if (uri) item.webp_uri = uri;
      const base64 = p.webp_base64 || p.webpBase64;
      if (base64) item.webp_base64 = base64;
      const strategy = p.strategy_id || p.strategyId || p.strategy;
      if (strategy) item.strategy_id = strategy;
      const repaymentType =
        p.repayment_type || p.repaymentType || p.schedule_type || p.scheduleType;
      if (repaymentType) item.repayment_type = repaymentType;
      return item;
    }

    if (typeRaw === 'repayment_capture') {
      const item = {
        event_type: 'repayment_capture',
        idempotency_key: eventKey,
        loan_id: p.loan_id || p.loanId,
        amount: p.amount
      };
      const installment =
        p.installment_no != null ? p.installment_no : p.installment;
      if (installment != null) item.installment_no = installment;
      const installmentId = p.installment_id || p.installmentId;
      if (installmentId) item.installment_id = installmentId;
      const channel = p.channel || p.method;
      if (channel) item.channel = channel;
      const captureTs = p.capture_timestamp || ev.createdAt;
      if (captureTs) item.capture_timestamp = captureTs;
      const receiptRef = p.receipt_ref || p.receiptRef;
      if (receiptRef) item.receipt_ref = receiptRef;
      return item;
    }

    return ev;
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
    const prevHash =
      seq === 1 ? '0'.repeat(64) : sandbox.auditLogs[sandbox.auditLogs.length - 1].recordHash;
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
        const evKey = ev.idempotency_key || ev.idempotencyKey;
        if (sandbox.seenIdempotencyKeys[evKey]) {
          duplicates += 1;
          results.push({ idempotency_key: evKey, status: 'duplicate', duplicate: true });
          continue;
        }
        sandbox.seenIdempotencyKeys[evKey] = true;
        const evType = String(ev.event_type || ev.eventType || '').toLowerCase();
        const p = ev.payload && typeof ev.payload === 'object' ? ev.payload : ev;

        if (evType === 'loan_origination') {
          const loanId = `LN-2026-${1001 + sandbox.loans.length}`;
          const income = Number(p.monthly_income != null ? p.monthly_income : p.monthlyIncome || 420);
          const debt = Number(
            p.existing_monthly_debt != null
              ? p.existing_monthly_debt
              : p.monthlyDebt != null
                ? p.monthlyDebt
                : 30
          );
          const principal = Number(
            p.principal_amount != null ? p.principal_amount : p.loanAmount || 0
          );
          const term = Number(p.term_months != null ? p.term_months : p.termMonths || 12);
          const dti = computeDti(income, debt, principal, term, sandbox.strategy.activeStrategy);
          sandbox.loans.unshift({
            loanId,
            borrowerName: p.fullName || p.borrower_id || p.borrowerId || 'Borrower',
            groupId: p.group_id || p.groupId || '',
            groupQuorum: p.groupQuorum || '4/3',
            principal,
            termMonths: term,
            monthlyIncome: income,
            monthlyDebt: debt,
            dtiPercent: dti,
            strategyUsed: `${sandbox.strategy.activeStrategy} (${sandbox.strategy.version})`,
            makerId: ev.actorUserId || state.userId,
            checkerId: null,
            status: 'PENDING_SCORE',
            disbursedAmount: 0,
            paidAmount: 0,
            remainingBalance: 0,
            scheduleType: p.repayment_type || p.scheduleType || 'declining',
            schedule: []
          });
          await appendSandboxAudit(
            'SYNC_LOAN_ORIGINATION',
            loanId,
            `Maker=${ev.actorUserId || state.userId}, PhotoSHA=${(p.webp_sha256 || p.photoSha256 || '').slice(0, 12)}`
          );
          results.push({ idempotency_key: evKey, loan_id: loanId, status: 'synced', duplicate: false });
        } else if (evType === 'repayment_capture') {
          sandbox.repayments.push({
            id: `PAY-${sandbox.repayments.length + 1}`,
            loanId: p.loan_id || p.loanId,
            installment: Number(p.installment_no != null ? p.installment_no : p.installment),
            amount: Number(p.amount),
            method: p.channel || p.method,
            receiptRef: p.receipt_ref || p.receiptRef,
            reconciled: false
          });
          await appendSandboxAudit(
            'SYNC_REPAYMENT',
            p.loan_id || p.loanId,
            `Receipt=${p.receipt_ref || p.receiptRef || ''}, Amount=${p.amount}`
          );
          results.push({ idempotency_key: evKey, status: 'captured', duplicate: false });
        }
        created += 1;
      }
      return {
        ok: true,
        status: 202,
        data: {
          processed_count: created,
          duplicate_count: duplicates,
          results,
          idempotent_replay: false,
          status: 'accepted'
        }
      };
    }

    if (method === 'GET' && path === '/loans') {
      return { ok: true, status: 200, data: { loans: sandbox.loans, strategy: sandbox.strategy } };
    }

    if (method === 'PUT' && path === '/strategies/active') {
      const name = (body && (body.strategy_id || body.strategy)) || 'StandardDTI';
      const map = {
        StandardDTI: { activeStrategy: 'StandardDTI', version: 'v1.0', maxDti: 40 },
        GroupGuaranteeDTI: { activeStrategy: 'GroupGuaranteeDTI', version: 'v2.1', maxDti: 48 },
        SeasonalCashFlowDTI: { activeStrategy: 'SeasonalCashFlowDTI', version: 'v3.0', maxDti: 52 }
      };
      sandbox.strategy = map[name] || map.StandardDTI;
      await appendSandboxAudit(
        'STRATEGY_HOT_SWAP',
        'SCORING_ENGINE',
        `${sandbox.strategy.activeStrategy} (${sandbox.strategy.version})`
      );
      return { ok: true, status: 200, data: sandbox.strategy };
    }

    if (method === 'POST' && path === '/underwriting/score') {
      const loanId = body && (body.loan_id || body.loanId);
      const loan = sandbox.loans.find((l) => l.loanId === loanId);
      if (!loan) return { ok: false, status: 404, data: { detail: 'Loan not found' } };
      loan.dtiPercent = computeDti(
        loan.monthlyIncome,
        loan.monthlyDebt,
        loan.principal,
        loan.termMonths,
        sandbox.strategy.activeStrategy
      );
      loan.strategyUsed = `${sandbox.strategy.activeStrategy} (${sandbox.strategy.version})`;
      await appendSandboxAudit(
        'DTI_RESCORE',
        loan.loanId,
        `DTI=${loan.dtiPercent}%, Strategy=${loan.strategyUsed}`
      );
      return {
        ok: true,
        status: 200,
        data: {
          loan_id: loan.loanId,
          strategy_id: sandbox.strategy.activeStrategy,
          dti_ratio: loan.dtiPercent,
          rule_version: String(sandbox.strategy.version).replace(/^v/, ''),
          verdict: loan.dtiPercent > 55 ? 'DECLINE' : loan.dtiPercent > 35 ? 'COMMITTEE_REVIEW' : 'AUTO_APPROVE'
        }
      };
    }

    if (method === 'POST' && path === '/underwriting/approve') {
      const loanId = body && (body.loan_id || body.loanId);
      const loan = sandbox.loans.find((l) => l.loanId === loanId);
      if (!loan) return { ok: false, status: 404, data: { detail: 'Loan not found' } };
      const makerId = (body && body.maker_id) || loan.makerId;
      const checkerId = (body && body.checker_id) || state.userId;
      if (makerId === checkerId) {
        await appendSandboxAudit(
          'SOD_VIOLATION_BLOCKED',
          loan.loanId,
          `Attempted self-approval by ${checkerId}`
        );
        return {
          ok: false,
          status: 403,
          data: {
            detail: `HTTP 403 Segregation of Duties Violation: Maker (${makerId}) cannot approve own loan as Checker (${checkerId}). Switch role to Branch Underwriter or Risk & Credit Committee.`
          }
        };
      }
      const decision = String((body && body.decision) || 'approved').toLowerCase();
      loan.checkerId = checkerId;
      loan.status =
        decision === 'declined' || decision === 'rejected' || decision === 'decline'
          ? 'DECLINED'
          : 'APPROVED';
      await appendSandboxAudit(`LOAN_${loan.status}`, loan.loanId, `Checker=${checkerId}`);
      return { ok: true, status: 200, data: { loan_id: loan.loanId, loan_status: loan.status } };
    }

    const disburseMatch = path.match(/^\/loans\/([^/]+)\/disburse$/);
    if (method === 'POST' && disburseMatch) {
      const loanId = disburseMatch[1];
      const loan = sandbox.loans.find((l) => l.loanId === loanId);
      if (!loan) return { ok: false, status: 404, data: { detail: 'Loan not found' } };
      if (loan.status !== 'APPROVED') {
        return {
          ok: false,
          status: 400,
          data: { detail: 'Loan must be APPROVED by Checker before disbursement.' }
        };
      }
      const scheduleType = (body && (body.schedule_type || body.scheduleType)) || 'declining';
      loan.status = 'DISBURSED';
      loan.disbursedAmount = loan.principal;
      loan.remainingBalance = loan.principal;
      loan.scheduleType = scheduleType;
      loan.schedule = buildAmortizationSchedule(loan.principal, loan.termMonths, scheduleType);
      await appendSandboxAudit(
        'LOAN_DISBURSED',
        loan.loanId,
        `Schedule=${scheduleType}, Principal=${loan.principal}`
      );
      return { ok: true, status: 200, data: { loan_id: loan.loanId, status: 'active', schedule_type: scheduleType, schedule: loan.schedule } };
    }

    if (method === 'POST' && path === '/repayments/capture') {
      if (idemKey && sandbox.seenIdempotencyKeys[idemKey]) {
        return { ok: true, status: 200, data: { duplicate: true } };
      }
      if (idemKey) sandbox.seenIdempotencyKeys[idemKey] = true;
      const loanId = body && (body.loan_id || body.loanId);
      sandbox.repayments.push({
        id: `PAY-${sandbox.repayments.length + 1}`,
        loanId,
        installment: Number(body.installment_no != null ? body.installment_no : body.installment),
        amount: Number(body.amount),
        method: body.channel || body.method,
        receiptRef: body.receipt_ref || body.receiptRef,
        reconciled: false
      });
      await appendSandboxAudit(
        'REPAYMENT_CAPTURED',
        loanId,
        `Receipt=${body.receipt_ref || body.receiptRef || ''}, Amount=${body.amount}`
      );
      return { ok: true, status: 200, data: { captured: true } };
    }

    if (method === 'POST' && path === '/repayments/reconcile') {
      const pending = sandbox.repayments.filter((r) => !r.reconciled);
      for (const pay of pending) {
        const loan = sandbox.loans.find((l) => l.loanId === pay.loanId);
        const schedRow =
          loan && loan.schedule
            ? loan.schedule.find((s) => s.installment === pay.installment)
            : null;
        const expected = schedRow ? schedRow.totalPayment : pay.amount;
        const variance = Number((pay.amount - expected).toFixed(2));
        const status = Math.abs(variance) <= 0.05 ? 'Matched' : 'Discrepancy';

        if (loan && status === 'Matched') {
          loan.paidAmount = Number((loan.paidAmount + pay.amount).toFixed(2));
          loan.remainingBalance = Math.max(
            0,
            Number((loan.remainingBalance - pay.amount).toFixed(2))
          );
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
      await appendSandboxAudit(
        'AUTO_RECON_BATCH',
        'RECON_ENGINE',
        `Processed=${pending.length} receipts`
      );
      return {
        ok: true,
        status: 200,
        data: { batches: sandbox.reconBatches, loans: sandbox.loans }
      };
    }

    if (method === 'GET' && path.startsWith('/audit/export')) {
      const format = path.includes('format=csv') ? 'csv' : 'json';
      if (format === 'csv') {
        const header = 'seq,event_type,actor_role,actor_id,entity,details,prev_hash,event_hash';
        const rows = sandbox.auditLogs.map((r) =>
          [r.seq, r.action, r.actorRole, r.actorId, r.entity, r.details, r.prevHash, r.recordHash].join(',')
        );
        return { ok: true, status: 200, data: [header].concat(rows).join('\n') };
      }
      return { ok: true, status: 200, data: { logs: sandbox.auditLogs } };
    }

    if (method === 'GET' && path === '/audit/verify') {
      for (let i = 0; i < sandbox.auditLogs.length; i += 1) {
        const row = sandbox.auditLogs[i];
        const expectedPrev =
          i === 0 ? '0'.repeat(64) : sandbox.auditLogs[i - 1].recordHash;
        const bodyStr = `${row.seq}|${row.timestamp}|${row.actorRole}|${row.actorId}|${row.action}|${row.entity}|${row.details}|${row.prevHash}`;
        const recomputed = await global.MfiOfflineDB.sha256Hex(bodyStr);
        if (row.prevHash !== expectedPrev || row.recordHash !== recomputed || row.tampered) {
          return {
            ok: true,
            status: 200,
            data: {
              valid: false,
              broken_at: row.seq,
              total_rows: sandbox.auditLogs.length,
              message: `Tamper detected at Seq #${row.seq}: hash mismatch.`
            }
          };
        }
      }
      return {
        ok: true,
        status: 200,
        data: {
          valid: true,
          broken_at: null,
          total_rows: sandbox.auditLogs.length,
          message: `Hash chain verified across ${sandbox.auditLogs.length} immutable records.`
        }
      };
    }

    if (method === 'POST' && path === '/audit/simulate-tamper') {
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
      options.deviceSignature ||
      global.MfiOfflineDB.makeDeviceSignature(state.userId, idempotencyKey, payloadHash);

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
      const data = contentType.includes('application/json')
        ? await response.json()
        : await response.text();
      return { ok: response.ok, status: response.status, data };
    } catch (_networkErr) {
      return handleSandbox(method, path, body, headers);
    }
  }

  async function listLoans() {
    const [loansRes, groupsRes, strategiesRes] = await Promise.all([
      request('GET', '/loans'),
      request('GET', '/groups'),
      request('GET', '/strategies')
    ]);
    if (!loansRes.ok || !Array.isArray(loansRes.data)) {
      return loansRes;
    }
    const groupMap = {};
    if (groupsRes.ok && Array.isArray(groupsRes.data)) {
      groupsRes.data.forEach((g) => {
        const members =
          g.member_count != null
            ? g.member_count
            : Array.isArray(g.members)
              ? g.members.length
              : 0;
        groupMap[g.group_id] = `${members}/${g.min_quorum != null ? g.min_quorum : 3}`;
      });
    }
    const strategies =
      strategiesRes.ok && Array.isArray(strategiesRes.data) ? strategiesRes.data : [];
    const active = strategies.find((s) => s.is_active) || strategies[0] || null;
    return {
      ok: true,
      status: loansRes.status,
      data: {
        loans: loansRes.data.map((loan) => normalizeLoan(loan, groupMap)),
        strategy: normalizeStrategy(active)
      }
    };
  }

  async function setActiveStrategy(strategy) {
    const res = await request('PUT', '/strategies/active', { strategy_id: strategy });
    if (res.ok && res.data && !res.data.activeStrategy) {
      res.data = normalizeStrategy(res.data);
    }
    return res;
  }

  async function getAuditLogs() {
    const res = await request('GET', '/audit/export?format=json');
    if (res.ok && res.data && Array.isArray(res.data.logs)) {
      res.data = Object.assign({}, res.data, {
        logs: res.data.logs.map(normalizeAuditRow)
      });
    }
    return res;
  }

  global.MfiApi = {
    ROLE_USERS,
    setActiveRole,
    getActiveActor,
    isUsingFallback: () => state.usingFallback,
    listBorrowers: () => request('GET', '/borrowers'),
    listGroups: () => request('GET', '/groups'),
    syncEvents: (events, idempotencyKey) => {
      const key = idempotencyKey || global.MfiOfflineDB.uuidv4();
      return request(
        'POST',
        '/sync/events',
        {
          idempotency_key: key,
          events: (events || []).map(normalizeSyncEvent)
        },
        { idempotencyKey: key }
      );
    },
    listLoans,
    setActiveStrategy,
    scoreLoan: (loanId) =>
      request('POST', '/underwriting/score', { loan_id: loanId }),
    approveLoan: (loanId, decision, makerId) => {
      const raw = String(decision || 'approved').toLowerCase();
      const normalized =
        raw === 'approve' || raw === 'approved'
          ? 'approved'
          : raw === 'decline' || raw === 'declined' || raw === 'reject' || raw === 'rejected'
            ? 'rejected'
            : raw;
      return request('POST', '/underwriting/approve', {
        loan_id: loanId,
        maker_id: makerId || 'usr-fco-01',
        checker_id: state.userId,
        decision: normalized
      });
    },
    disburseLoan: (loanId, scheduleType, idempotencyKey) => {
      const key = idempotencyKey || global.MfiOfflineDB.uuidv4();
      return request(
        'POST',
        `/loans/${encodeURIComponent(loanId)}/disburse`,
        { schedule_type: scheduleType || 'declining', idempotency_key: key },
        { idempotencyKey: key }
      );
    },
    captureRepayment: (payload, idempotencyKey) => {
      const key = idempotencyKey || global.MfiOfflineDB.uuidv4();
      const body = {
        loan_id: payload.loanId || payload.loan_id,
        amount: Number(payload.amount),
        idempotency_key: key
      };
      if (payload.installment_no != null) {
        body.installment_no = Number(payload.installment_no);
      } else if (payload.installment != null) {
        body.installment_no = Number(payload.installment);
      } else if (payload.installmentId || payload.installment_id) {
        body.installment_id = payload.installmentId || payload.installment_id;
      }
      if (payload.method || payload.channel) body.channel = payload.method || payload.channel;
      if (payload.receiptRef || payload.receipt_ref) {
        body.receipt_ref = payload.receiptRef || payload.receipt_ref;
      }
      if (payload.captureTimestamp || payload.capture_timestamp) {
        body.capture_timestamp = payload.captureTimestamp || payload.capture_timestamp;
      }
      return request('POST', '/repayments/capture', body, { idempotencyKey: key });
    },
    runReconciliation: () => request('POST', '/repayments/reconcile', {}),
    getAuditLogs,
    exportAudit: (format) =>
      request(
        'GET',
        `/audit/export?format=${encodeURIComponent(format === 'csv' ? 'csv' : 'json')}`
      ),
    verifyAuditChain: () => request('GET', '/audit/verify'),
    simulateTamper: () => request('POST', '/audit/simulate-tamper', {}),
    restoreDemo: () => request('POST', '/demo/reset', {})
  };
})(window);
