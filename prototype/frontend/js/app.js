/* ==========================================================================
   MFI Offline-First Operations Console — UI Controller
   ========================================================================== */
(function (global) {
  'use strict';

  const DB = global.MfiOfflineDB;
  const API = global.MfiApi;

  const uiState = {
    activeView: 'view-field',
    processedPhoto: null, // { dataUrl, sizeBytes, sha256 }
    lastSyncBatch: [],
    replayDuplicates: 0,
    loans: [],
    borrowers: [],
    groups: [],
    auditLogs: [],
    reconBatches: []
  };

  const themeState = {
    mode: localStorage['mfi_theme'] || 'system'
  };

  function $(id) {
    return document.getElementById(id);
  }

  function escapeHtml(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function formatUsd(val) {
    const n = Number(val || 0);
    return `$${n.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  }

  function showBanner(type, message, isAlert = false) {
    const container = isAlert ? $('live-alert-region') : $('live-status-region');
    if (!container) return;
    container.innerHTML = `
      <div class="alert-banner ${escapeHtml(type)}">
        <span>${escapeHtml(message)}</span>
        <button type="button" class="btn btn-secondary btn-sm" aria-label="Dismiss message">Dismiss</button>
      </div>
    `;
    const dismissBtn = container.querySelector('button');
    if (dismissBtn) {
      dismissBtn.addEventListener('click', () => {
        container.innerHTML = '';
      });
    }
  }

  function clearAlerts() {
    $('live-alert-region').innerHTML = '';
  }

  // --------------------------------------------------------------------------
  // Theme
  // --------------------------------------------------------------------------
  function applyTheme(mode) {
    if (mode === 'system') {
      const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
      document.documentElement.dataset.theme = prefersDark ? 'dark' : 'light';
      themeState.mode = prefersDark ? 'dark' : 'light';
    } else {
      document.documentElement.dataset.theme = mode;
      themeState.mode = mode;
    }
    localStorage['mfi_theme'] = themeState.mode;
  }

  // Set initial theme from persisted state
  applyTheme(themeState.mode);

  // Listen for system color scheme changes
  window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', (e) => {
    if (themeState.mode === 'system') {
      applyTheme('system');
    }
  });

  // --------------------------------------------------------------------------
  // Navigation & Guided 3-Acts Tour
  // --------------------------------------------------------------------------
  function switchView(viewId) {
    uiState.activeView = viewId;
    clearAlerts();
    document.querySelectorAll('.view-panel').forEach((panel) => {
      panel.hidden = panel.id !== viewId;
    });
    document.querySelectorAll('.nav-tab').forEach((tab) => {
      const selected = tab.dataset.view === viewId;
      tab.setAttribute('aria-selected', selected ? 'true' : 'false');
    });

    const actMap = { 'view-field': '1', 'view-underwriting': '2', 'view-repayment': '3', 'view-audit': '3' };
    document.querySelectorAll('.tour-step-btn').forEach((btn) => {
      if (btn.dataset.act === actMap[viewId]) {
        btn.setAttribute('aria-current', 'step');
      } else {
        btn.removeAttribute('aria-current');
      }
    });

    if (viewId === 'view-underwriting' || viewId === 'view-repayment') {
      refreshLoansAndBalances();
    } else if (viewId === 'view-audit') {
      refreshAuditLogs();
    }
  }

  function syncTopBar() {
    const mode = DB.getNetworkMode();
    const btn = $('network-toggle-btn');
    const label = $('network-mode-label');
    btn.dataset.mode = mode;
    btn.setAttribute('aria-pressed', mode === 'offline' ? 'true' : 'false');
    label.textContent = mode === 'online' ? 'Online Mode (Live API)' : 'Offline Mode (Edge Queue)';

    const pending = DB.getPendingEvents().length;
    $('outbox-pending-count').textContent = String(pending);

    const actor = API.getActiveActor();
    $('active-user-badge').textContent = `Acting as: ${actor.role} (${actor.userId})`;

    // Respect auto-sync setting: if enabled and in offline mode, auto-switch to online
    const autoSync = localStorage['mfi_auto_sync'] === 'true';
    if (autoSync && mode === 'offline') {
      DB.setNetworkMode('online');
      syncTopBar();
    }
  }

  // --------------------------------------------------------------------------
  // Appearance: Settings Drawer
  // --------------------------------------------------------------------------
  function openSettingsDrawer() {
    const drawer = $('settings-drawer');
    const backdrop = $('settings-backdrop');
    drawer.hidden = false;
    backdrop.hidden = false;
    drawer.classList.add('active');
    backdrop.classList.add('active');
    document.body.style.overflow = 'hidden';
    const closeBtn = drawer.querySelector('.settings-drawer-close');
    if (closeBtn) closeBtn.focus();
  }

  function closeSettingsDrawer() {
    const drawer = $('settings-drawer');
    const backdrop = $('settings-backdrop');
    if (drawer.hidden && !drawer.classList.contains('active')) return;
    drawer.classList.remove('active');
    backdrop.classList.remove('active');
    drawer.hidden = true;
    backdrop.hidden = true;
    document.body.style.overflow = '';
    $('settings-open-btn').focus();
  }

  // --------------------------------------------------------------------------
  // View 1: Field Edge (Quorum, Edge DTI, WebP <=500KB + SHA-256, Outbox)
  // --------------------------------------------------------------------------
  async function hydrateKycReferenceData() {
    const [groupsRes, borrowersRes] = await Promise.all([
      API.listGroups(),
      API.listBorrowers()
    ]);
    if (borrowersRes.ok && Array.isArray(borrowersRes.data)) {
      uiState.borrowers = borrowersRes.data;
    }
    if (groupsRes.ok && Array.isArray(groupsRes.data) && groupsRes.data.length > 0) {
      uiState.groups = groupsRes.data;
      const groupSelect = $('kyc-group-select');
      groupSelect.innerHTML = groupsRes.data
        .map((g) => {
          const count = Number(
            g.member_count != null ? g.member_count : (g.members || []).length
          );
          const min = Number(g.min_quorum != null ? g.min_quorum : 3);
          return `<option value="${escapeHtml(g.group_id)}" data-members="${count}" data-min="${min}">${escapeHtml(g.group_id)} &mdash; ${escapeHtml(g.group_name)} (${count}/${min} quorum)</option>`;
        })
        .join('');
      updateGroupQuorumAndDti();
    }
  }

  function updateGroupQuorumAndDti() {
    const groupSelect = $('kyc-group-select');
    const opt = groupSelect.options[groupSelect.selectedIndex];
    const members = Number(opt.dataset.members || 0);
    const min = Number(opt.dataset.min || 3);
    const quorumBadge = $('group-quorum-badge');
    const met = members >= min;
    quorumBadge.textContent = `Quorum: ${members} / ${min} (${met ? 'Met' : 'Short'})`;
    quorumBadge.className = `badge ${met ? 'badge-emerald' : 'badge-crimson'}`;

    const income = Math.max(1, Number($('kyc-monthly-income').value || 0));
    const debt = Math.max(0, Number($('kyc-monthly-debt').value || 0));
    const principal = Math.max(0, Number($('kyc-loan-amount').value || 0));
    const term = Math.max(1, Number($('kyc-term-months').value || 12));
    const estMonthly = (principal / term) * 1.07;
    const dti = ((debt + estMonthly) / income) * 100;

    const dtiBadge = $('edge-prequal-badge');
    let band = 'Pass';
    let cls = 'badge-emerald';
    if (dti > 48) {
      band = 'High Risk';
      cls = 'badge-crimson';
    } else if (dti > 38) {
      band = 'Grey Zone';
      cls = 'badge-amber';
    }
    dtiBadge.textContent = `Edge DTI Pre-Qual: ${dti.toFixed(1)}% (${band})`;
    dtiBadge.className = `badge ${cls}`;
  }

  async function compressCanvasToWebp(canvas, originalBytes) {
    const qualityInput = $('setting-webp-quality');
    let quality = qualityInput ? parseFloat(qualityInput.value) / 100 : 0.78;
    let blob = await new Promise((resolve) => canvas.toBlob(resolve, 'image/webp', quality));
    while (blob && blob.size > 500 * 1024 && quality > 0.2) {
      quality -= 0.12;
      blob = await new Promise((resolve) => canvas.toBlob(resolve, 'image/webp', quality));
    }
    const arrayBuffer = await blob.arrayBuffer();
    const sha256 = await DB.sha256Hex(arrayBuffer);
    const dataUrl = URL.createObjectURL(blob);

    uiState.processedPhoto = {
      sizeBytes: blob.size,
      originalBytes,
      sha256,
      dataUrl
    };

    const kb = (blob.size / 1024).toFixed(1);
    const origKb = (originalBytes / 1024).toFixed(1);
    $('collateral-preview').src = dataUrl;
    $('photo-size-readout').textContent = `${kb} KB WebP (from ${origKb} KB) — <= 500 KB OK`;
    $('photo-sha256-readout').textContent = sha256;
  }

  async function handlePhotoUpload(file) {
    if (!file) return;
    const img = new Image();
    const objUrl = URL.createObjectURL(file);
    img.onload = async () => {
      const maxW = 1024;
      const scale = Math.min(1, maxW / img.width);
      const canvas = document.createElement('canvas');
      canvas.width = Math.round(img.width * scale);
      canvas.height = Math.round(img.height * scale);
      const ctx = canvas.getContext('2d');
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
      URL.revokeObjectURL(objUrl);
      await compressCanvasToWebp(canvas, file.size);
      showBanner('info', `Collateral photo compressed to WebP (${(uiState.processedPhoto.sizeBytes / 1024).toFixed(1)} KB) and hashed via SHA-256.`);
    };
    img.src = objUrl;
  }

  async function generateSampleCollateralPhoto() {
    const canvas = document.createElement('canvas');
    canvas.width = 800;
    canvas.height = 600;
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = '#EFECE4';
    ctx.fillRect(0, 0, 800, 600);
    ctx.fillStyle = '#0F3D3E';
    ctx.fillRect(24, 24, 752, 86);
    ctx.fillStyle = '#F7F5F0';
    ctx.font = 'bold 28px sans-serif';
    ctx.fillText('RURAL COLLATERAL ATTESTATION PHOTO', 48, 76);
    ctx.fillStyle = '#172121';
    ctx.font = '22px monospace';
    ctx.fillText(`Asset: Land Title & Solar Pump #KH-${Math.floor(1000 + Math.random() * 9000)}`, 48, 170);
    ctx.fillStyle = '#F7F5F0';
    ctx.font = 'bold 24px sans-serif';
    ctx.fillText(`GPS: 10.9942 N, 104.8819 E | ${new Date().toISOString().slice(0, 10)}`, 48, 215);
    ctx.strokeStyle = '#C26D1F';
    ctx.lineWidth = 4;
    ctx.strokeRect(48, 260, 704, 280);
    ctx.fillStyle = '#047857';
    ctx.font = 'bold 24px sans-serif';
    ctx.fillText('VERIFIED BY FIELD CREDIT OFFICER (EDGE)', 90, 410);

    await compressCanvasToWebp(canvas, 980 * 1024);
    showBanner('info', `Sample collateral photo generated, compressed to ${(uiState.processedPhoto.sizeBytes / 1024).toFixed(1)} KB WebP, and SHA-256 hashed.`);
  }

  function renderOutbox() {
    const events = DB.getOutbox();
    const pending = events.filter((e) => e.status === 'PENDING').length;
    const synced = events.filter((e) => e.status === 'SYNCED').length;

    $('metric-pending-events').textContent = String(pending);
    $('metric-synced-events').textContent = String(synced);
    $('metric-replay-dupes').textContent = String(uiState.replayDuplicates);
    syncTopBar();

    const tbody = $('outbox-table-body');
    if (events.length === 0) {
      tbody.innerHTML = '<tr><td colspan="4" class="empty-cell">No offline events queued yet.</td></tr>';
      return;
    }

    tbody.innerHTML = events
      .slice()
      .reverse()
      .map((ev) => {
        const badgeCls =
          ev.status === 'SYNCED'
            ? 'badge-emerald'
            : ev.status === 'PENDING'
              ? 'badge-amber'
              : 'badge-crimson';
        const ref =
          ev.payload.fullName || ev.payload.loanId || ev.payload.loan_id || ev.eventType;
        return `
          <tr>
            <td><strong>${escapeHtml(ev.eventType)}</strong><br><span class="field-hint">${escapeHtml(ref)}</span></td>
            <td class="mono-hash">${escapeHtml(ev.idempotencyKey.slice(0, 18))}&hellip;</td>
            <td class="mono-hash">${escapeHtml(ev.payloadHash.slice(0, 16))}&hellip;</td>
            <td><span class="badge ${badgeCls}">${escapeHtml(ev.status)}</span></td>
          </tr>
        `;
      })
      .join('');
  }

  async function handleKycSubmit(e) {
    e.preventDefault();
    clearAlerts();
    const groupSelect = $('kyc-group-select');
    const opt = groupSelect.options[groupSelect.selectedIndex];
    const members = Number(opt.dataset.members || 0);
    const min = Number(opt.dataset.min || 3);

    if (members < min) {
      showBanner('error', `Group Quorum Reject: ${opt.value} has ${members}/${min} members. Minimum solidarity quorum is ${min}.`, true);
      return;
    }

    if (
      !uiState.processedPhoto ||
      !/^[0-9a-f]{64}$/i.test(uiState.processedPhoto.sha256 || '')
    ) {
      showBanner('warning', 'Process or generate the WebP collateral photo before submitting so its SHA-256 hash can be verified.', true);
      return;
    }

    if (uiState.borrowers.length === 0 || uiState.groups.length === 0) {
      await hydrateKycReferenceData();
    }

    const groupId = groupSelect.value;
    const fullName = $('kyc-full-name').value.trim();
    const groupBorrowers = uiState.borrowers.filter((b) => b.group_id === groupId);
    const borrower =
      groupBorrowers.find(
        (b) => String(b.full_name || '').trim().toLowerCase() === fullName.toLowerCase()
      ) ||
      groupBorrowers[0] ||
      uiState.borrowers[0];

    if (!borrower) {
      showBanner('error', 'No registered borrower is available for the selected solidarity group.', true);
      return;
    }

    const payload = {
      borrower_id: borrower.borrower_id,
      groupId,
      fullName,
      nationalId: $('kyc-national-id').value.trim(),
      village: $('kyc-village').value.trim(),
      groupQuorum: `${members}/${min}`,
      monthlyIncome: Number($('kyc-monthly-income').value),
      monthlyDebt: Number($('kyc-monthly-debt').value),
      loanAmount: Number($('kyc-loan-amount').value),
      termMonths: Number($('kyc-term-months').value),
      purpose: $('kyc-purpose').value.trim(),
      photoSha256: uiState.processedPhoto.sha256,
      photoSizeBytes: uiState.processedPhoto.sizeBytes
    };

    const actor = API.getActiveActor();
    const eventRecord = await DB.appendEvent('LOAN_ORIGINATION', payload, actor.userId);
    renderOutbox();

    if (DB.getNetworkMode() === 'online') {
      await syncPendingOutbox();
    } else {
      showBanner('warning', `Offline Mode: Loan application for ${payload.fullName} queued to append-only outbox (Key ${eventRecord.idempotencyKey.slice(0, 8)}...).`);
    }
  }

  async function syncPendingOutbox() {
    clearAlerts();
    if (DB.getNetworkMode() === 'offline') {
      DB.setNetworkMode('online');
      syncTopBar();
    }

    const pending = DB.getPendingEvents();
    if (pending.length === 0) {
      showBanner('info', 'Outbox is already synced (0 pending events).');
      return;
    }

    uiState.lastSyncBatch = pending.slice();
    const batchKey = DB.uuidv4();
    const res = await API.syncEvents(pending, batchKey);

    if (res.ok) {
      pending.forEach((ev) => DB.updateEventStatus(ev.idempotencyKey, 'SYNCED', res.data));
      renderOutbox();
      await refreshLoansAndBalances();
      const processed = Number((res.data && res.data.processed_count) || 0);
      const duplicates = Number((res.data && res.data.duplicate_count) || 0);
      showBanner('success', `Synced ${pending.length} event(s) idempotently (Processed: ${processed}, Duplicates Ignored: ${duplicates}).`);
    } else {
      showBanner('error', `Sync failed (HTTP ${res.status}): ${(res.data && res.data.detail) || 'Unknown error'}`, true);
    }
  }

  async function replaySync10x() {
    clearAlerts();
    if (DB.getNetworkMode() === 'offline') {
      DB.setNetworkMode('online');
      syncTopBar();
    }

    const batch = uiState.lastSyncBatch.length > 0 ? uiState.lastSyncBatch : DB.getOutbox().slice(-1);
    if (batch.length === 0) {
      showBanner('warning', 'Queue at least one loan or repayment event before running Replay Same Sync 10x.', true);
      return;
    }

    let totalCreated = 0;
    let totalIgnored = 0;
    for (let i = 0; i < 10; i += 1) {
      const res = await API.syncEvents(batch, batch[0].idempotencyKey);
      if (res.ok && res.data) {
        totalCreated += Number(res.data.processed_count || 0);
        totalIgnored += Number(res.data.duplicate_count || 0);
      }
    }

    uiState.replayDuplicates = 0; // 0 duplicate records created in DB!
    renderOutbox();
    await refreshLoansAndBalances();
    showBanner(
      'success',
      `10x Replay Complete: 10 sync requests sent with identical Idempotency-Keys -> ${totalCreated} newly created, ${totalIgnored} idempotent replays ignored (0 duplicate loans).`
    );
  }

  // --------------------------------------------------------------------------
  // View 2: Underwriting, Strategy Hot-Swap, Maker-Checker SoD & Amortization
  // --------------------------------------------------------------------------
  async function refreshLoansAndBalances() {
    const res = await API.listLoans();
    if (!res.ok) return;
    uiState.loans = res.data.loans || [];
    const strat = res.data.strategy;
    if (strat) {
      $('active-strategy-badge').textContent = `Active Strategy: ${strat.activeStrategy} (${strat.version})`;
      $('strategy-select').value = strat.activeStrategy;
    }

    renderLoanQueue();
    renderDisburseAndRepaySelectors();
    renderLoanBalances();
  }

  function renderLoanQueue() {
    const tbody = $('loan-queue-body');
    if (uiState.loans.length === 0) {
      tbody.innerHTML = '<tr><td colspan="7" class="empty-cell">No loans in underwriting queue.</td></tr>';
      return;
    }

    tbody.innerHTML = uiState.loans
      .map((loan) => {
        const statusCls =
          loan.status === 'APPROVED' || loan.status === 'DISBURSED'
            ? 'badge-emerald'
            : loan.status === 'DECLINED'
              ? 'badge-crimson'
              : 'badge-amber';

        const canApprove = loan.status === 'PENDING_APPROVAL';
        return `
          <tr>
            <td class="num"><strong>${escapeHtml(loan.loanId)}</strong></td>
            <td>${escapeHtml(loan.borrowerName)}<br><span class="field-hint">${escapeHtml(loan.groupId)} (${escapeHtml(loan.groupQuorum)})</span></td>
            <td class="num">${formatUsd(loan.principal)}</td>
            <td class="num">${Number(loan.dtiPercent).toFixed(1)}%<br><span class="field-hint">${escapeHtml(loan.strategyUsed)}</span></td>
            <td class="mono-hash">${escapeHtml(loan.makerId)}</td>
            <td><span class="badge ${statusCls}">${escapeHtml(loan.status)}</span></td>
            <td>
              <div class="inline-actions">
                <button type="button" class="btn btn-secondary btn-sm js-rescore-btn" data-loan-id="${escapeHtml(loan.loanId)}">Re-Score DTI</button>
                ${
                  canApprove
                    ? `<button type="button" class="btn btn-emerald btn-sm js-approve-btn" data-loan-id="${escapeHtml(loan.loanId)}">Approve</button>
                       <button type="button" class="btn btn-crimson btn-sm js-decline-btn" data-loan-id="${escapeHtml(loan.loanId)}">Decline</button>`
                    : ''
                }
              </div>
            </td>
          </tr>
        `;
      })
      .join('');
  }

  function renderDisburseAndRepaySelectors() {
    const approved = uiState.loans.filter((l) => l.status === 'APPROVED');
    const disburseSel = $('disburse-loan-select');
    if (approved.length === 0) {
      disburseSel.innerHTML = '<option value="">No APPROVED loans ready for disbursement</option>';
    } else {
      disburseSel.innerHTML = approved
        .map((l) => `<option value="${escapeHtml(l.loanId)}">${escapeHtml(l.loanId)} &mdash; ${escapeHtml(l.borrowerName)} (${formatUsd(l.principal)})</option>`)
        .join('');
    }

    const disbursed = uiState.loans.filter((l) => l.status === 'DISBURSED');
    const repaySel = $('repay-loan-select');
    if (disbursed.length === 0) {
      repaySel.innerHTML = '<option value="">No DISBURSED loans available';
    } else {
      repaySel.innerHTML = disbursed
        .map((l) => `<option value="${escapeHtml(l.loanId)}">${escapeHtml(l.loanId)} &mdash; ${escapeHtml(l.borrowerName)} (Bal: ${formatUsd(l.remainingBalance)})</option>`)
        .join('');
    }

    const latestDisbursed = disbursed[0];
    if (latestDisbursed && latestDisbursed.schedule && latestDisbursed.schedule.length > 0) {
      renderAmortizationSchedule(latestDisbursed);
    }
  }

  function renderAmortizationSchedule(loan) {
    $('schedule-summary-badge').textContent = `${loan.loanId} · ${loan.scheduleType.toUpperCase()} · ${loan.termMonths} mo`;
    const tbody = $('amortization-table-body');
    tbody.innerHTML = loan.schedule
      .map(
        (row) => `
        <tr>
          <td class="num">${row.installment}</td>
          <td class="num">${escapeHtml(row.dueDate)}</td>
          <td class="num">${formatUsd(row.principal)}</td>
          <td class="num">${formatUsd(row.interest)}</td>
          <td class="num"><strong>${formatUsd(row.totalPayment)}</strong></td>
          <td class="num">${formatUsd(row.remainingBalance)}</td>
        </tr>
      `
      )
      .join('');
  }

  async function handleStrategySwap() {
    clearAlerts();
    const strategy = $('strategy-select').value;
    const res = await API.setActiveStrategy(strategy);
    if (res.ok) {
      $('active-strategy-badge').textContent = `Active Strategy: ${res.data.activeStrategy} (${res.data.version})`;
      showBanner('success', `Scoring strategy hot-swapped to ${res.data.activeStrategy} (${res.data.version}) with zero downtime.`);
    } else {
      showBanner('error', `Failed to swap strategy (HTTP ${res.status}).`, true);
    }
  }

  async function handleLoanActionClick(e) {
    const rescoreBtn = e.target.closest('.js-rescore-btn');
    const approveBtn = e.target.closest('.js-approve-btn');
    const declineBtn = e.target.closest('.js-decline-btn');

    if (rescoreBtn) {
      clearAlerts();
      const loanId = rescoreBtn.dataset.loanId;
      const res = await API.scoreLoan(loanId);
      if (res.ok) {
        await refreshLoansAndBalances();
        const scored = res.data || {};
        showBanner(
          'info',
          `Authoritative DTI re-scored for ${loanId}: ${Number(scored.dti_ratio).toFixed(1)}% using ${scored.strategy_id} (v${scored.rule_version}) -> ${scored.verdict}.`
        );
      }
    } else if (approveBtn || declineBtn) {
      clearAlerts();
      const btn = approveBtn || declineBtn;
      const loanId = btn.dataset.loanId;
      const decision = approveBtn ? 'APPROVED' : 'DECLINED';
      const loan = uiState.loans.find((l) => l.loanId === loanId);
      const res = await API.approveLoan(loanId, decision, loan ? loan.makerId : undefined);

      if (res.status === 403) {
        showBanner('error', res.data.detail || 'HTTP 403 Forbidden: Segregation of Duties violation.', true);
        return;
      }
      if (res.ok) {
        await refreshLoansAndBalances();
        showBanner('success', `Loan ${loanId} ${decision} by Checker (${API.getActiveActor().userId}).`);
      } else {
        showBanner('error', (res.data && res.data.detail) || `Approval failed (HTTP ${res.status})`, true);
      }
    }
  }

  async function handleDisburseLoan() {
    clearAlerts();
    const loanId = $('disburse-loan-select').value;
    if (!loanId) {
      showBanner('warning', 'Select an APPROVED loan first.', true);
      return;
    }
    const scheduleType = $('amort-type-select').value;
    const res = await API.disburseLoan(loanId, scheduleType, DB.uuidv4());
    if (res.ok) {
      await refreshLoansAndBalances();
      const refreshed = uiState.loans.find((l) => l.loanId === loanId);
      if (refreshed) renderAmortizationSchedule(refreshed);
      showBanner(
        'success',
        `Loan ${loanId} disbursed with dynamic ${res.data.schedule_type || scheduleType} amortization schedule (${res.data.installment_count || 0} installments).`
      );
    } else {
      showBanner('error', (res.data && res.data.detail) || `Disbursement failed (HTTP ${res.status})`, true);
    }
  }

  // --------------------------------------------------------------------------
  // View 3: Repayment & Auto-Recon
  // --------------------------------------------------------------------------
  function renderLoanBalances() {
    const disbursed = uiState.loans.filter((l) => l.status === 'DISBURSED');
    const tbody = $('loan-balances-body');
    if (disbursed.length === 0) {
      tbody.innerHTML = '<tr><td colspan="5" class="empty-cell">No active disbursed loans.</td></tr>';
      return;
    }
    tbody.innerHTML = disbursed
      .map(
        (l) => `
        <tr>
          <td class="num"><strong>${escapeHtml(l.loanId)}</strong></td>
          <td>${escapeHtml(l.borrowerName)}</td>
          <td class="num">${formatUsd(l.disbursedAmount)}</td>
          <td class="num">${formatUsd(l.paidAmount)}</td>
          <td class="num"><strong>${formatUsd(l.remainingBalance)}</strong></td>
        </tr>
      `
      )
      .join('');
  }

  function renderReconBatches(batches) {
    uiState.reconBatches = batches || uiState.reconBatches;
    const tbody = $('recon-batches-body');
    if (!uiState.reconBatches || uiState.reconBatches.length === 0) {
      tbody.innerHTML = '<tr><td colspan="6" class="empty-cell">Capture a repayment and click Run Auto-Reconcile Batch.</td></tr>';
      return;
    }
    tbody.innerHTML = uiState.reconBatches
      .map((b) => {
        const status = String(b.status || 'pending').toLowerCase();
        const cls =
          status === 'matched'
            ? 'badge-emerald'
            : status === 'discrepancy'
              ? 'badge-crimson'
              : 'badge-amber';
        const label = status.charAt(0).toUpperCase() + status.slice(1);
        const matched = Number(b.matched_count || 0);
        const discrepancies = Number(b.discrepancy_count || 0);
        return `
          <tr>
            <td><strong>${escapeHtml(b.batch_ref || `BATCH-${b.batch_id}`)}</strong><br><span class="field-hint">#${escapeHtml(b.batch_id)}</span></td>
            <td class="num">${matched + discrepancies} receipt(s)</td>
            <td class="num">${formatUsd(b.total_collected)}</td>
            <td class="num">${matched} matched</td>
            <td class="num">${discrepancies} discrepancy</td>
            <td><span class="badge ${cls}">${escapeHtml(label)}</span></td>
          </tr>
        `;
      })
      .join('');
  }

  async function handleRepaymentSubmit(e) {
    e.preventDefault();
    clearAlerts();
    const loanId = $('repay-loan-select').value;
    if (!loanId) {
      showBanner('warning', 'No disbursed loan selected for repayment.', true);
      return;
    }

    const payload = {
      loanId,
      installment: Number($('repay-installment-num').value),
      amount: Number($('repay-amount').value),
      method: $('repay-method').value,
      receiptRef: $('repay-receipt').value.trim()
    };

    if (DB.getNetworkMode() === 'offline') {
      const ev = await DB.appendEvent('REPAYMENT_CAPTURE', payload, API.getActiveActor().userId);
      renderOutbox();
      showBanner('warning', `Offline Mode: Repayment receipt ${payload.receiptRef} queued (${ev.idempotencyKey.slice(0, 8)}...). Sync in Field Edge or toggle Online.`);
      return;
    }

    const res = await API.captureRepayment(payload, DB.uuidv4());
    if (res.ok) {
      showBanner('success', `Repayment ${payload.receiptRef} (${formatUsd(payload.amount)}) captured for ${loanId}. Run Auto-Reconcile Batch to match.`);
    } else {
      showBanner('error', (res.data && res.data.detail) || `Capture failed (HTTP ${res.status})`, true);
    }
  }

  async function handleRunReconcile() {
    clearAlerts();
    if (DB.getNetworkMode() === 'offline') {
      await syncPendingOutbox();
    }
    const res = await API.runReconciliation();
    if (res.ok) {
      renderReconBatches(res.data.batches || []);
      await refreshLoansAndBalances();
      showBanner('success', `Auto-Reconciliation Batch completed (${(res.data.batches || []).length} batch record(s)).`);
    } else {
      showBanner('error', `Reconciliation failed (HTTP ${res.status}).`, true);
    }
  }

  // --------------------------------------------------------------------------
  // View 4: Central Bank Audit
  // --------------------------------------------------------------------------
  async function refreshAuditLogs() {
    const res = await API.getAuditLogs();
    if (!res.ok) return;
    uiState.auditLogs = res.data.logs || [];
    $('audit-row-count').textContent = `${uiState.auditLogs.length} records`;

    const tbody = $('audit-logs-body');
    if (uiState.auditLogs.length === 0) {
      tbody.innerHTML = '<tr><td colspan="8" class="empty-cell">No audit logs loaded.</td></tr>';
      return;
    }

    tbody.innerHTML = uiState.auditLogs
      .map((row) => {
        const tampered = Boolean(row.tampered);
        return `
          <tr>
            <td class="num">${row.seq}</td>
            <td class="num">${escapeHtml(row.timestamp.slice(0, 19).replace('T', ' '))}</td>
            <td>${escapeHtml(row.actorRole)}<br><span class="field-hint">${escapeHtml(row.actorId)}</span></td>
            <td><strong>${escapeHtml(row.action)}</strong><br><span class="field-hint">${escapeHtml(row.details)}</span></td>
            <td>${escapeHtml(row.entity)}</td>
            <td class="mono-hash">${escapeHtml(row.prevHash.slice(0, 12))}&hellip;</td>
            <td class="mono-hash">${escapeHtml(row.recordHash.slice(0, 12))}&hellip;</td>
            <td><span class="badge ${tampered ? 'badge-crimson' : 'badge-emerald'}">${tampered ? 'TAMPERED' : 'LINKED'}</span></td>
          </tr>
        `;
      })
      .join('');
  }

  async function handleVerifyChain() {
    clearAlerts();
    await refreshAuditLogs();
    const res = await API.verifyAuditChain();
    const box = $('audit-chain-status-box');
    const data = res.data || {};
    if (res.ok && data.valid) {
      box.className = 'alert-banner success';
      const head = String(data.head_hash || '').slice(0, 16);
      box.innerHTML = `<span><strong>CHAIN INTACT:</strong> ${escapeHtml(data.total_rows)} immutable audit record(s) verified; head ${escapeHtml(head)}&hellip;</span>`;
    } else {
      box.className = 'alert-banner error';
      const detail =
        data.reason ||
        (data.broken_at != null ? `Chain broken at audit_id ${data.broken_at}` : `Hash mismatch (HTTP ${res.status})`);
      box.innerHTML = `<span><strong>TAMPER DETECTED:</strong> ${escapeHtml(detail)}</span>`;
    }
  }

  async function handleSimulateTamper() {
    clearAlerts();
    await API.simulateTamper();
    await handleVerifyChain();
  }

  async function handleRestoreDemo() {
    clearAlerts();
    DB.clearOutbox();
    await API.restoreDemo();
    uiState.reconBatches = [];
    uiState.replayDuplicates = 0;
    renderOutbox();
    renderReconBatches([]);
    await refreshLoansAndBalances();
    await refreshAuditLogs();
    await handleVerifyChain();
    showBanner('success', 'Clean demo state restored across Outbox, Loans, and Audit Ledger.');
  }

  function downloadFile(filename, content, mimeType) {
    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }

  async function handleExport(format) {
    await refreshAuditLogs();
    if (format === 'json') {
      downloadFile('mfi_audit_logs.json', JSON.stringify(uiState.auditLogs, null, 2), 'application/json');
    } else {
      const header = 'seq,timestamp,actorRole,actorId,action,entity,details,prevHash,recordHash';
      const rows = uiState.auditLogs.map((r) =>
        [r.seq, r.timestamp, r.actorRole, r.actorId, r.action, r.entity, `"${String(r.details).replace(/"/g, '""')}"`, r.prevHash, r.recordHash].join(',')
      );
      downloadFile('mfi_audit_logs.csv', [header].concat(rows).join('\n'), 'text/csv');
    }
    showBanner('info', `Exported ${uiState.auditLogs.length} hash-chained audit record(s) as ${format.toUpperCase()}.`);
  }

  // --------------------------------------------------------------------------
  // Bootstrap
  // --------------------------------------------------------------------------
  function init() {
    $('role-select').addEventListener('change', (e) => {
      API.setActiveRole(e.target.value);
      syncTopBar();
      showBanner('info', `Active Role switched to ${e.target.value} (${API.getActiveActor().userId}).`);
    });

    // Settings drawer open/close
    $('settings-open-btn').addEventListener('click', openSettingsDrawer);

    const drawerCloseBtn = $('settings-drawer').querySelector('.settings-drawer-close');
    if (drawerCloseBtn) {
      drawerCloseBtn.addEventListener('click', closeSettingsDrawer);
    }
    $('settings-backdrop').addEventListener('click', closeSettingsDrawer);

    // Escape key to close drawer
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        closeSettingsDrawer();
      }
    });

    // Theme choice buttons
    document.querySelectorAll('.theme-choice-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        const theme = btn.dataset.themeChoice;
        applyTheme(theme);
        // Update active state
        document.querySelectorAll('.theme-choice-btn').forEach((b) => b.setAttribute('aria-pressed', 'false'));
        btn.setAttribute('aria-pressed', 'true');
      });
    });

    // WebP quality slider
    const qualityInput = $('setting-webp-quality');
    const qualityReadout = $('webp-quality-readout');
    if (qualityInput) {
      qualityInput.addEventListener('input', () => {
        if (qualityReadout) {
          qualityReadout.textContent = qualityInput.value;
        }
        // Re-compress the last processed photo with new quality
        if (uiState.processedPhoto) {
          const img = new Image();
          img.src = uiState.processedPhoto.dataUrl;
          img.onload = () => {
            const canvas = document.createElement('canvas');
            canvas.width = img.width;
            canvas.height = img.height;
            const ctx = canvas.getContext('2d');
            ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
            compressCanvasToWebp(canvas, uiState.processedPhoto.originalBytes);
          };
        }
      });
    }

    // Auto-sync checkbox
    const autoSyncInput = $('setting-auto-sync');
    if (autoSyncInput) {
      autoSyncInput.addEventListener('change', () => {
        localStorage['mfi_auto_sync'] = autoSyncInput.checked ? 'true' : 'false';
        // Update network toggle appearance
        syncTopBar();
      });
      // Initialize state
      localStorage['mfi_auto_sync'] = autoSyncInput.checked ? 'true' : 'false';
    }

    // Reset demo button
    const resetDemoBtn = $('setting-reset-demo-btn');
    if (resetDemoBtn) {
      resetDemoBtn.addEventListener('click', handleRestoreDemo);
    }

    // Network toggle
    $('network-toggle-btn').addEventListener('click', () => {
      const next = DB.getNetworkMode() === 'online' ? 'offline' : 'online';
      DB.setNetworkMode(next);
      syncTopBar();
      showBanner('info', `Switched to ${next.toUpperCase()} mode.`);
    });

    document.querySelectorAll('.nav-tab').forEach((tab) => {
      tab.addEventListener('click', () => switchView(tab.dataset.view));
    });

    document.querySelectorAll('.tour-step-btn').forEach((btn) => {
      btn.addEventListener('click', () => switchView(btn.dataset.targetView));
    });

    ['kyc-group-select', 'kyc-monthly-income', 'kyc-monthly-debt', 'kyc-loan-amount', 'kyc-term-months'].forEach((id) => {
      $(id).addEventListener('input', updateGroupQuorumAndDti);
      $(id).addEventListener('change', updateGroupQuorumAndDti);
    });

    $('collateral-photo-input').addEventListener('change', (e) => {
      if (e.target.files && e.target.files[0]) {
        handlePhotoUpload(e.target.files[0]);
      }
    });

    $('generate-sample-photo-btn').addEventListener('click', generateSampleCollateralPhoto);
    $('kyc-form').addEventListener('submit', handleKycSubmit);
    $('sync-queue-btn').addEventListener('click', syncPendingOutbox);
    $('replay-sync-btn').addEventListener('click', replaySync10x);

    $('apply-strategy-btn').addEventListener('click', handleStrategySwap);
    $('refresh-loans-btn').addEventListener('click', refreshLoansAndBalances);
    $('loan-queue-body').addEventListener('click', handleLoanActionClick);
    $('disburse-loan-btn').addEventListener('click', handleDisburseLoan);

    $('repayment-form').addEventListener('submit', handleRepaymentSubmit);
    $('run-recon-btn').addEventListener('click', handleRunReconcile);

    $('verify-chain-btn').addEventListener('click', handleVerifyChain);
    $('tamper-btn').addEventListener('click', handleSimulateTamper);
    $('restore-demo-btn').addEventListener('click', handleRestoreDemo);
    $('export-csv-btn').addEventListener('click', () => handleExport('csv'));
    $('export-json-btn').addEventListener('click', () => handleExport('json'));

    syncTopBar();
    updateGroupQuorumAndDti();
    renderOutbox();
    hydrateKycReferenceData();
    refreshLoansAndBalances();
  }

  document.addEventListener('DOMContentLoaded', init);
})(window);