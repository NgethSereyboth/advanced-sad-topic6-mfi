(() => {
  const root = document.querySelector('#root');
  const KHR_RATE = 4100;
  const STEPS = [
    { no: 1, slug: '1-origination', title: 'Origination & Application', owner: 'maker', track: 'business_credit' },
    { no: 2, slug: '2-kyc', title: 'KYC & Document Verification', owner: 'maker', track: 'business_credit' },
    { no: 3, slug: '3-bureau-aml', title: 'CBC Bureau & AML Screening', owner: 'checker', track: 'business_credit' },
    { no: 4, slug: '4-appraisal', title: 'Credit Appraisal & Scoring', owner: 'maker', track: 'business_credit' },
    { no: 5, slug: '5-approval', title: 'Credit Decision & Approval', owner: 'checker', track: 'business_credit' },
    { no: 6, slug: '6-offer-agreement', title: 'Offer & Loan Agreement', owner: 'maker', track: 'business_credit' },
    { no: 7, slug: '7-collateral', title: 'Collateral Perfection', owner: 'maker', track: 'business_credit' },
    { no: 8, slug: '8-booking', title: 'FLEXCUBE Account Booking', owner: 'checker', track: 'operations_core' },
    { no: 9, slug: '9-disbursement', title: 'Disbursement & Schedule', owner: 'checker', track: 'operations_core' },
    { no: 10, slug: '10-repayment', title: 'Repayment Collection', owner: 'maker', track: 'operations_core' },
    { no: 11, slug: '11-monitoring', title: 'DPD Aging & NPL Monitoring', owner: 'checker', track: 'operations_core' },
    { no: 12, slug: '12-close-recover', title: 'Closure & Collateral Release', owner: 'checker', track: 'operations_core' }
  ];
  const NAV = ['dashboard', 'lifecycle', 'borrowers', 'offline', 'repayments', 'strategies', 'reports'];

  let page = 'dashboard';
  let user = null;
  let demoUsers = [];
  let branches = [];
  let loans = [];
  let loanDetail = null;
  let selectedLoanId = '';
  let stepIdx = 0;
  let borrowers = [];
  let groups = [];
  let repayments = [];
  let strategiesData = { strategies: [], rules: [] };
  let portfolioReport = { loans: [], total_portfolio_usd: 0 };
  let auditLogs = [];
  let auditVerify = null;
  let usersList = [];
  let stats = {};
  let currency = localStorage.getItem('ccm.currency') || 'USD';

  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const money = usd => {
    const val = Number(usd) || 0;
    if (currency === 'KHR') return `${new Intl.NumberFormat('en-US', { maximumFractionDigits: 0 }).format(Math.round(val * KHR_RATE))} ៛`;
    return `$${new Intl.NumberFormat('en-US', { minimumFractionDigits: 0, maximumFractionDigits: 2 }).format(val)}`;
  };
  const toast = (m, isErr = false) => {
    const e = document.createElement('div');
    e.className = 'toast';
    if (isErr) e.style.borderColor = 'var(--danger, #b91c1c)';
    e.textContent = m;
    document.body.append(e);
    setTimeout(() => e.remove(), 3500);
  };
  const field = (label, name, val = '', type = 'text', attrs = '') =>
    `<label class="field">${label}<input name="${name}" type="${type}" value="${esc(val)}" ${attrs}></label>`;
  const selectField = (label, name, options, selected = '') =>
    `<label class="field">${label}<select name="${name}">${options.map(([v, t]) => `<option value="${esc(v)}" ${String(v) === String(selected) ? 'selected' : ''}>${esc(t)}</option>`).join('')}</select></label>`;
  const formFields = arr => `<div class="form-grid">${arr.join('')}</div>`;
  const table = (title, heads, bodyRows) =>
    `<article class="card"><h2>${title}</h2><div class="table-wrap"><table><thead><tr>${heads.map(x => `<th>${x}</th>`).join('')}</tr></thead><tbody>${bodyRows || `<tr><td colspan="${heads.length}" class="muted">No records available.</td></tr>`}</tbody></table></div></article>`;

  async function loadLoanDetail(id) {
    if (!id) { loanDetail = null; return; }
    try {
      loanDetail = await CCMApi.get(`/lifecycle/loans/${id}`);
      const cur = Number(loanDetail?.loan?.current_step || 1);
      stepIdx = Math.min(Math.max(cur - 1, 0), 11);
    } catch { loanDetail = null; }
  }

  async function load() {
    if (!user) return;
    const [s, b, l, g, r, br, st, rep, al, av] = await Promise.allSettled([
      CCMApi.get('/dashboard/stats'),
      CCMApi.get('/borrowers'),
      CCMApi.get('/lifecycle/loans'),
      CCMApi.get('/groups'),
      CCMApi.get('/repayments'),
      CCMApi.get('/branches'),
      CCMApi.get('/strategies'),
      CCMApi.get('/reports/portfolio'),
      CCMApi.get('/audit/logs'),
      CCMApi.get('/audit/verify')
    ]);
    stats = s.status === 'fulfilled' ? s.value : {};
    borrowers = b.status === 'fulfilled' ? (b.value || []) : [];
    loans = l.status === 'fulfilled' ? (l.value || []) : [];
    groups = g.status === 'fulfilled' ? (g.value || []) : [];
    repayments = r.status === 'fulfilled' ? (r.value || []) : [];
    branches = br.status === 'fulfilled' ? (br.value || []) : [];
    strategiesData = st.status === 'fulfilled' ? (st.value || { strategies: [], rules: [] }) : { strategies: [], rules: [] };
    portfolioReport = rep.status === 'fulfilled' ? (rep.value || { loans: [], total_portfolio_usd: 0 }) : { loans: [], total_portfolio_usd: 0 };
    auditLogs = al.status === 'fulfilled' ? (al.value || []) : [];
    auditVerify = av.status === 'fulfilled' ? av.value : null;
    if (user.role === 'admin') {
      try { usersList = await CCMApi.get('/users'); } catch { usersList = []; }
    } else {
      usersList = [];
    }
    if (!selectedLoanId && loans.length) selectedLoanId = loans[0].loan_id;
    if (selectedLoanId) await loadLoanDetail(selectedLoanId);
  }

  function header() {
    return `<header class="topbar">
      <div class="brand">CCM <small>COMMUNITY MICROFINANCE</small></div>
      <span class="top-spacer"></span>
      <span class="pill ${CCMApi.isOffline() ? '' : 'online'}">${CCMApi.isOffline() ? 'Offline' : 'Online'}</span>
      <span class="rolemeta">${esc(user?.full_name || user?.username)} · ${esc(user?.role)} · ${esc(user?.lifecycle_role || 'readonly')} · ${esc(user?.branch_id || '')}</span>
      <button id="lang" type="button">${CCM_I18N.lang.toUpperCase()}</button>
      <button id="currency" type="button">${currency}</button>
      <button id="theme" type="button" title="Toggle theme">◐</button>
      <button id="logout" type="button">Sign out</button>
    </header>`;
  }

  function sidebar() {
    return `<aside><div class="nav-label">WORKSPACES</div><nav class="nav">${NAV.map(n => `<button type="button" data-page="${n}" class="${page === n ? 'active' : ''}">${CCM_I18N.t(n)}</button>`).join('')}</nav></aside>`;
  }

  function dashboard() {
    const kpis = [
      ['Total Portfolio', money(stats.total_portfolio_usd || 0)],
      ['Active Loans', String(stats.active_loans ?? 0)],
      ['Pending Approvals', String(stats.pending_approvals ?? 0)],
      ['PAR >30d %', `${stats.par_ratio_pct ?? 0}%`],
      ['Borrowers', String(stats.borrowers_count ?? borrowers.length)],
      ['Sync Queue', String(CCMQueue.all().length)]
    ];
    const brRows = (stats.branch_breakdown || []).map(x =>
      `<tr><td>${esc(x.branch_id)}</td><td class="num">${x.loans || 0}</td><td class="num">${money(x.portfolio_usd || 0)}</td></tr>`
    ).join('');
    const audRows = (stats.recent_audit || []).slice(0, 6).map(x =>
      `<tr><td class="mono">${esc(x.event_type)}</td><td>${esc(x.entity_id)}</td><td>${esc(x.actor_id)}</td></tr>`
    ).join('');
    return `<div class="eyebrow">Portfolio overview · ${currency}</div><h1>${CCM_I18N.t('dashboard')}</h1>
      <div class="grid kpis">${kpis.map(([a, b]) => `<article class="card kpi"><label>${a}</label><strong>${esc(b)}</strong></article>`).join('')}</div>
      <div class="grid two">
        ${table('Branch breakdown', ['Branch', 'Loans', `Portfolio (${currency})`], brRows)}
        ${table('Recent audit events', ['Event', 'Entity', 'Actor'], audRows)}
      </div>`;
  }

  function stepFormHtml(step, l, b) {
    const n = step.no;
    if (n === 1) {
      const brOpts = borrowers.map(x => [x.borrower_id, `${x.full_name} (${x.borrower_id})`]);
      const strats = (strategiesData.strategies?.length ? strategiesData.strategies : ['StandardDTI', 'GroupGuaranteeDTI', 'SeasonalCashFlowDTI']).map(s => [s, s]);
      return formFields([
        selectField('Borrower', 'borrower_id', brOpts, l.borrower_id || ''),
        field('Amount (USD)', 'amount_usd', l.amount_usd || 1200, 'number'),
        field('Term (months)', 'term_months', l.term_months || 12, 'number'),
        field('Interest rate (%)', 'interest_rate_pct', l.interest_rate_pct || 18, 'number'),
        selectField('Repayment method', 'repayment_method', [['declining', 'Declining Balance'], ['flat', 'Flat Rate'], ['seasonal', 'Seasonal']], l.repayment_method || 'declining'),
        selectField('Scoring strategy', 'scoring_strategy', strats, l.scoring_strategy || 'StandardDTI')
      ]);
    }
    if (n === 4) {
      const estEmi = Math.round(((Number(l.amount_usd) || 1000) / (Number(l.term_months) || 12)) * 1.15);
      return formFields([
        field('Proposed monthly EMI (USD)', 'proposed_emi', estEmi, 'number'),
        field('Appraisal notes', 'notes', 'Cash flow & household capacity verified')
      ]) + (l.dti_ratio != null ? `<p class="statusline" style="margin-top:10px">Current DTI: <strong>${l.dti_ratio}</strong> · DSCR: <strong>${l.dscr_ratio}</strong> · Risk Band: <strong>${esc(l.risk_band || '—')}</strong></p>` : '');
    }
    if (n === 7) {
      return formFields([
        selectField('Collateral type', 'collateral_type', [['land_title', 'Hard/Soft Land Title'], ['guarantee', 'Solidarity Group Guarantee'], ['chattel', 'Equipment / Chattel']], 'land_title'),
        field('Valuation (USD)', 'valuation_usd', Math.round((Number(l.amount_usd) || 1000) * 1.5), 'number'),
        field('Document reference', 'document_ref', 'DOC-KH-2026-01'),
        selectField('Perfected', 'perfected', [['true', 'Yes — Perfected'], ['false', 'No']], 'true')
      ]);
    }
    if (n === 10) {
      return formFields([
        field('Installment #', 'installment_no', 1, 'number'),
        field('Amount (USD)', 'amount_usd', 100, 'number'),
        selectField('Channel', 'channel', [['cash', 'Branch Cash'], ['wing', 'Wing / Mobile'], ['aba', 'ABA Bank']], 'wing'),
        field('Reference #', 'reference_no', 'TXN-2026-001')
      ]);
    }
    if (n === 12) {
      return formFields([
        selectField('Final status', 'status', [['closed', 'Closed (Paid in Full)'], ['recovered', 'Recovered / Settled']], 'closed'),
        field('Closure & collateral release notes', 'notes', 'All installments settled; collateral released')
      ]);
    }
    return formFields([
      field(`${step.title} notes`, 'notes', `Completed ${step.title} verification`)
    ]);
  }

  function lifecycle() {
    const l = loanDetail?.loan || {};
    const b = loanDetail?.borrower || {};
    const wf = loanDetail?.workflow || [];
    const schedules = loanDetail?.schedules || [];
    const step = STEPS[stepIdx];
    const wfRow = wf.find(w => w.step_no === step.no);
    const isCompleted = wfRow?.status === 'completed';
    const wrongOwner = step.owner === 'maker' ? 'uw.dara' : 'fco.sokha';
    const rightOwner = step.owner === 'maker' ? 'fco.sokha' : 'uw.dara';

    return `<div class="eyebrow">MAKER / CHECKER · ${esc(l.loan_id || 'New Loan')} · ${esc(l.status || 'new')}</div>
      <h1>${CCM_I18N.t('lifecycle')}</h1>
      <div class="toolbar">
        <select id="loanSelect" aria-label="Select loan">
          <option value="">— New Loan (Step 1) —</option>
          ${loans.map(x => `<option value="${esc(x.loan_id)}" ${x.loan_id === selectedLoanId ? 'selected' : ''}>${esc(x.loan_id)} · ${money(x.amount_usd)} · Step ${x.current_step}/12 (${esc(x.status)})</option>`).join('')}
        </select>
        <button type="button" class="btn primary" id="newLoanBtn">New Loan (Step 1)</button>
      </div>
      <div class="lifecycle">
        <div class="card rail">
          ${STEPS.map((s, i) => {
            const w = wf.find(x => x.step_no === s.no);
            const st = selectedLoanId ? (w?.status || 'pending') : (i === 0 ? 'current' : 'pending');
            return `${i === 0 ? '<div class="track">TRACK 1 · BUSINESS & CREDIT RISK</div>' : ''}${i === 7 ? '<div class="track">TRACK 2 · OPERATIONS & CORE BANKING</div>' : ''}
              <div class="step ${i === stepIdx ? 'selected' : ''} ${st}" data-step="${i}">
                <span class="stepno">${s.no}</span>
                <div>
                  <div class="step-title">${s.title}</div>
                  <div class="step-meta">${s.owner.toUpperCase()} · ${esc(st)}</div>
                </div>
              </div>`;
          }).join('')}
        </div>
        <div class="card">
          <div class="eyebrow">STEP ${step.no} / 12 · OWNER: ${step.owner.toUpperCase()} · STATUS: ${esc(wfRow?.status || 'pending').toUpperCase()}</div>
          <h2>${step.title}</h2>
          ${selectedLoanId ? `<p class="statusline" style="margin-bottom:12px">Borrower: <strong>${esc(b.full_name || l.borrower_id)}</strong> · Principal: <strong>${money(l.amount_usd)}</strong> · FLEXCUBE: <strong class="mono">${esc(l.flexcube_account_no || '—')}</strong></p>` : ''}
          <form id="stepForm">${stepFormHtml(step, l, b)}</form>
          <div class="toolbar" style="margin-top:16px">
            <button type="button" class="btn primary" id="submitStep">${step.no === 1 && !selectedLoanId ? 'Create Loan (Step 1)' : isCompleted ? `Re-submit Step ${step.no}` : `Submit Step ${step.no}`}</button>
            <button type="button" class="btn" id="nextStep">Next: ${STEPS[Math.min(stepIdx + 1, 11)].title} →</button>
            <button type="button" class="btn quiet" id="switchRole" data-target-user="${rightOwner}">Switch to ${rightOwner} (${step.owner})</button>
            <button type="button" class="btn quiet" id="test403" data-wrong-user="${wrongOwner}">Test 403 (${wrongOwner})</button>
          </div>
          ${schedules.length ? `<div style="margin-top:18px">${table('Amortization schedule', ['#', 'Due Date', `Principal (${currency})`, `Interest (${currency})`, `Total (${currency})`, `Paid (${currency})`, 'Status'], schedules.map(s => `<tr><td>${s.installment_no}</td><td>${esc(s.due_date)}</td><td class="num">${money(s.principal_usd)}</td><td class="num">${money(s.interest_usd)}</td><td class="num">${money(s.total_due_usd)}</td><td class="num">${money(s.paid_usd)}</td><td><span class="badge">${esc(s.status)}</span></td></tr>`).join(''))}</div>` : ''}
        </div>
      </div>`;
  }

  function borrowersView() {
    const bRows = borrowers.map(x =>
      `<tr><td>${esc(x.full_name)}</td><td class="mono">${esc(x.borrower_id)}</td><td>${esc(x.phone || '—')}</td><td>${esc(x.branch_id)}</td><td class="num">${money(x.monthly_income_usd)}</td><td><span class="badge">${esc(x.kyc_status)}</span></td><td>${x.kyc_status !== 'verified' ? `<button type="button" class="btn quiet verify-kyc" data-id="${esc(x.borrower_id)}">Verify KYC</button>` : '—'}</td></tr>`
    ).join('');
    const gRows = groups.map(x =>
      `<tr><td>${esc(x.group_name)}</td><td class="mono">${esc(x.group_id)}</td><td>${esc(x.branch_id)}</td><td class="num">${x.member_count || 0}</td><td><span class="badge">${esc(x.status)}</span></td></tr>`
    ).join('');
    return `<h1>${CCM_I18N.t('borrowers')}</h1>
      <div class="toolbar">
        <input id="search" placeholder="Search borrowers..." aria-label="Search borrowers">
        <button type="button" class="btn primary" id="newBorrower">New Borrower</button>
        <button type="button" class="btn" id="newGroup">Create Group</button>
      </div>
      <div class="grid two">
        ${table('Borrower directory', ['Name', 'ID', 'Phone', 'Branch', `Income (${currency})`, 'KYC', 'Action'], bRows)}
        ${table('Solidarity groups', ['Group Name', 'ID', 'Branch', 'Members', 'Status'], gRows)}
      </div>`;
  }

  function offlineView() {
    const q = CCMQueue.all();
    return `<h1>${CCM_I18N.t('offline')}</h1>
      <div class="toolbar">
        <button type="button" class="btn" id="offlineToggle">${CCMApi.isOffline() ? 'Disable Offline Mode (Go Online)' : 'Enable Offline Mode'}</button>
        <button type="button" class="btn" id="queueBorrower">Queue Offline Borrower</button>
        <button type="button" class="btn" id="queueRepayment">Queue Offline Repayment</button>
        <button type="button" class="btn primary" id="syncBtn">Sync Now (${q.length})</button>
      </div>
      ${table('Local offline queue (idempotent)', ['Idempotency Key', 'Type', 'Payload', 'Created'], q.map(x => `<tr><td class="mono">${esc(x.event_id)}</td><td>${esc(x.type)}</td><td class="mono">${esc(JSON.stringify(x.payload))}</td><td>${esc(x.created_at)}</td></tr>`).join(''))}`;
  }

  function repaymentsView() {
    const rRows = repayments.map(x =>
      `<tr><td class="mono">${esc(x.repayment_id)}</td><td class="mono">${esc(x.loan_id)}</td><td class="num">${x.installment_no}</td><td class="num">${money(x.amount_usd)}</td><td>${esc(x.channel)}</td><td><span class="badge">${esc(x.recon_status)}</span></td><td>${!x.reconciled ? `<button type="button" class="btn quiet recon-btn" data-id="${esc(x.repayment_id)}">Reconcile</button>` : 'Reconciled'}</td></tr>`
    ).join('');
    return `<h1>${CCM_I18N.t('repayments')}</h1>
      <div class="toolbar">
        <button type="button" class="btn primary" id="newRepaymentBtn">Record Repayment</button>
      </div>
      ${table('Repayment ledger', ['Repayment ID', 'Loan ID', 'Inst #', `Amount (${currency})`, 'Channel', 'Status', 'Action'], rRows)}`;
  }

  function strategiesView() {
    const rulesMap = {};
    (strategiesData.rules || []).forEach(r => { try { rulesMap[r.rule_key] = JSON.parse(r.value_json); } catch { rulesMap[r.rule_key] = r.value_json; } });
    return `<h1>${CCM_I18N.t('strategies')}</h1>
      <div class="grid two">
        <article class="card">
          <h2>Active GoF Scoring Strategies</h2>
          <ul>${(strategiesData.strategies || []).map(s => `<li><strong>${esc(s)}</strong></li>`).join('')}</ul>
        </article>
        <article class="card">
          <h2>Credit Policy Thresholds (Admin / Committee)</h2>
          <form id="rulesForm">
            ${formFields([
              field('Max DTI Ratio (e.g. 0.45)', 'dti_limit', rulesMap.dti_limit ?? 0.45, 'number', 'step="0.01"'),
              field('Min DSCR Ratio (e.g. 1.0)', 'dscr_min', rulesMap.dscr_min ?? 1.0, 'number', 'step="0.05"')
            ])}
            <div class="toolbar" style="margin-top:12px"><button type="submit" class="btn primary">Update Rules</button></div>
          </form>
        </article>
      </div>`;
  }

  function reportsView() {
    const v = auditVerify || { valid: true, total_entries: 0, message: '' };
    const logRows = auditLogs.slice().reverse().slice(0, 20).map(x =>
      `<tr><td class="num">${x.log_id}</td><td class="mono">${esc(x.event_type)}</td><td>${esc(x.entity_id)}</td><td>${esc(x.actor_id)}</td><td class="mono">${esc(String(x.entry_hash || '').slice(0, 14))}…</td></tr>`
    ).join('');
    const userRows = usersList.map(u =>
      `<tr><td class="mono">${esc(u.username)}</td><td>${esc(u.full_name)}</td><td>${esc(u.role)}</td><td>${esc(u.lifecycle_role)}</td><td>${esc(u.branch_id)}</td><td><span class="badge">${esc(u.status)}</span></td></tr>`
    ).join('');
    return `<h1>${CCM_I18N.t('reports')}</h1>
      <div class="toolbar">
        <button type="button" class="btn primary" id="verifyAuditBtn">Verify SHA-256 Chain</button>
        <button type="button" class="btn" id="tamperBtn">Simulate Tamper (Admin)</button>
        <button type="button" class="btn quiet" id="resetDemoBtn">Reset Demo Data (Admin)</button>
      </div>
      <div class="card statusline" style="margin-bottom:16px">
        NBC Portfolio Total: <strong>${money(portfolioReport.total_portfolio_usd || 0)}</strong> (${(portfolioReport.loans || []).length} loans) ·
        Audit Chain Integrity: <strong style="color:${v.valid ? 'green' : 'crimson'}">${v.valid ? 'VALID' : 'BROKEN'}</strong> (${v.total_entries} entries — ${esc(v.message)})
      </div>
      <div class="grid two">
        ${table('SHA-256 Hash-Chained Audit Log', ['#', 'Event', 'Entity', 'Actor', 'Entry Hash'], logRows)}
        ${user.role === 'admin' ? table('User Management (Admin)', ['Username', 'Name', 'Role', 'Lifecycle', 'Branch', 'Status'], userRows) : `<article class="card"><h2>User Management</h2><p class="muted">Sign in as <strong>admin.kosal</strong> to manage users.</p></article>`}
      </div>`;
  }

  function view() {
    if (page === 'dashboard') return dashboard();
    if (page === 'lifecycle') return lifecycle();
    if (page === 'borrowers') return borrowersView();
    if (page === 'offline') return offlineView();
    if (page === 'repayments') return repaymentsView();
    if (page === 'strategies') return strategiesView();
    if (page === 'reports') return reportsView();
    return dashboard();
  }

  function render() {
    if (!user) {
      const demos = demoUsers.length ? demoUsers.map(u => u.username) : ['fco.sokha', 'uw.dara', 'rcc.vanna', 'fin.bopha', 'admin.kosal', 'aud.nbc'];
      root.innerHTML = `<main class="login"><section class="login-box">
        <div class="eyebrow">Cambodia Community Microfinance · MFI-DLMS</div>
        <h1>Sign in</h1>
        <form id="loginForm">${formFields([field('Username', 'username', 'fco.sokha'), field('Password', 'password', 'ccm2026', 'password')])}
          <button type="submit" class="btn primary" style="margin-top:14px">Sign in</button>
        </form>
        <div class="eyebrow" style="margin-top:20px">ONE-CLICK DEMO ACCESS · PASSWORD: ccm2026</div>
        <div class="demo-list">${demos.map(n => `<button type="button" class="btn demo" data-user="${esc(n)}">${esc(n)}</button>`).join('')}</div>
      </section></main>`;
      return;
    }
    root.innerHTML = `<div class="app">${header()}<div class="layout">${sidebar()}<main class="main">${view()}</main></div></div>`;
    bind();
  }

  function bind() {
    document.querySelectorAll('[data-page]').forEach(b => b.onclick = () => { page = b.dataset.page; render(); });
    document.querySelector('#logout')?.addEventListener('click', async () => {
      try { await CCMApi.logout(); } catch {}
      localStorage.removeItem('ccm.token'); user = null; render();
    });
    document.querySelector('#theme')?.addEventListener('click', () => {
      document.documentElement.dataset.theme = document.documentElement.dataset.theme === 'dark' ? '' : 'dark';
      localStorage.setItem('ccm.theme', document.documentElement.dataset.theme);
    });
    document.querySelector('#lang')?.addEventListener('click', () => { CCM_I18N.set(CCM_I18N.lang === 'en' ? 'kh' : 'en'); render(); });
    document.querySelector('#currency')?.addEventListener('click', () => {
      currency = currency === 'USD' ? 'KHR' : 'USD';
      localStorage.setItem('ccm.currency', currency);
      render();
    });

    // Lifecycle bindings
    document.querySelectorAll('[data-step]').forEach(x => x.onclick = () => { stepIdx = +x.dataset.step; render(); });
    document.querySelector('#nextStep')?.addEventListener('click', () => { stepIdx = Math.min(stepIdx + 1, 11); render(); });
    document.querySelector('#loanSelect')?.addEventListener('change', async e => {
      selectedLoanId = e.target.value;
      if (selectedLoanId) await loadLoanDetail(selectedLoanId);
      else { loanDetail = null; stepIdx = 0; }
      render();
    });
    document.querySelector('#newLoanBtn')?.addEventListener('click', () => { selectedLoanId = ''; loanDetail = null; stepIdx = 0; render(); });
    document.querySelector('#submitStep')?.addEventListener('click', () => submitStep(false));
    document.querySelector('#switchRole')?.addEventListener('click', e => login(e.target.dataset.targetUser, 'ccm2026'));
    document.querySelector('#test403')?.addEventListener('click', async e => {
      await login(e.target.dataset.wrongUser, 'ccm2026');
      await submitStep(true);
    });

    // Borrowers & groups
    document.querySelector('#search')?.addEventListener('input', e => {
      const q = e.target.value.toLowerCase();
      document.querySelectorAll('tbody tr').forEach(r => { r.hidden = !r.textContent.toLowerCase().includes(q); });
    });
    document.querySelectorAll('.verify-kyc').forEach(b => b.onclick = async () => {
      try { await CCMApi.patch(`/borrowers/${b.dataset.id}/kyc`, { kyc_status: 'verified' }); toast('KYC verified'); await load(); render(); } catch (e) { toast(e.message, true); }
    });
    document.querySelector('#newBorrower')?.addEventListener('click', () => modal('New Borrower', [
      field('Full name', 'full_name'), field('National ID', 'national_id'), field('Phone', 'phone'),
      field('Branch', 'branch_id', 'BR-PP'), field('Monthly income (USD)', 'monthly_income_usd', 800, 'number'), field('Monthly expense (USD)', 'monthly_expense_usd', 250, 'number')
    ], '/borrowers'));
    document.querySelector('#newGroup')?.addEventListener('click', () => modal('Create Solidarity Group', [
      field('Group name', 'group_name'), field('Branch', 'branch_id', 'BR-PP')
    ], '/groups'));

    // Offline queue
    document.querySelector('#offlineToggle')?.addEventListener('click', () => { CCMApi.setOffline(!CCMApi.isOffline()); render(); });
    document.querySelector('#queueBorrower')?.addEventListener('click', () => {
      CCMQueue.add('borrower_create', { full_name: `Offline Borrower ${Date.now() % 1000}`, branch_id: user.branch_id || 'BR-PP', monthly_income_usd: 600 });
      render();
    });
    document.querySelector('#queueRepayment')?.addEventListener('click', () => {
      CCMQueue.add('repayment_capture', { loan_id: selectedLoanId || 'L1', amount_usd: 75 });
      render();
    });
    document.querySelector('#syncBtn')?.addEventListener('click', syncNow);

    // Repayments
    document.querySelector('#newRepaymentBtn')?.addEventListener('click', () => modal('Record Repayment', [
      selectField('Loan', 'loan_id', loans.map(x => [x.loan_id, `${x.loan_id} (${money(x.amount_usd)})`]), selectedLoanId),
      field('Installment #', 'installment_no', 1, 'number'),
      field('Amount (USD)', 'amount_usd', 100, 'number'),
      selectField('Channel', 'channel', [['cash', 'Cash'], ['wing', 'Wing'], ['aba', 'ABA']], 'wing')
    ], '/repayments'));
    document.querySelectorAll('.recon-btn').forEach(b => b.onclick = async () => {
      try { await CCMApi.post('/repayments/reconcile', { repayment_id: b.dataset.id }); toast('Repayment reconciled'); await load(); render(); } catch (e) { toast(e.message, true); }
    });

    // Strategies
    document.querySelector('#rulesForm')?.addEventListener('submit', async e => {
      e.preventDefault();
      const raw = Object.fromEntries(new FormData(e.target));
      try {
        await CCMApi.put('/strategies/rules', { dti_limit: Number(raw.dti_limit), dscr_min: Number(raw.dscr_min) });
        toast('Credit rules updated'); await load(); render();
      } catch (err) { toast(err.message, true); }
    });

    // Reports, Audit & Admin
    document.querySelector('#verifyAuditBtn')?.addEventListener('click', async () => {
      try { auditVerify = await CCMApi.get('/audit/verify'); toast(auditVerify.valid ? 'Audit chain VALID' : 'Audit chain BROKEN!', !auditVerify.valid); render(); } catch (e) { toast(e.message, true); }
    });
    document.querySelector('#tamperBtn')?.addEventListener('click', async () => {
      try { await CCMApi.post('/audit/simulate-tamper', {}); auditVerify = await CCMApi.get('/audit/verify'); toast('Tamper simulated — chain broken!', true); render(); } catch (e) { toast(e.message, true); }
    });
    document.querySelector('#resetDemoBtn')?.addEventListener('click', async () => {
      try { await CCMApi.post('/demo/reset', {}); toast('Demo database reset'); selectedLoanId = ''; await load(); render(); } catch (e) { toast(e.message, true); }
    });
  }

  async function modal(title, fieldsHtml, path) {
    const v = await new Promise(resolve => {
      const d = document.createElement('div');
      d.className = 'login';
      d.innerHTML = `<section class="login-box"><h2>${title}</h2><form>${formFields(fieldsHtml)}<div class="toolbar" style="margin-top:12px"><button type="submit" class="btn primary">Save</button><button type="button" class="btn cancel">Cancel</button></div></form></section>`;
      document.body.append(d);
      d.querySelector('.cancel').onclick = () => { d.remove(); resolve(null); };
      d.querySelector('form').onsubmit = e => { e.preventDefault(); resolve(Object.fromEntries(new FormData(e.target))); d.remove(); };
    });
    if (v) {
      for (const k of ['monthly_income_usd', 'monthly_expense_usd', 'amount_usd', 'installment_no']) if (v[k] !== undefined) v[k] = Number(v[k]);
      try { await CCMApi.post(path, v); toast('Saved'); await load(); render(); } catch (e) { toast(e.message, true); }
    }
  }

  async function submitStep(is403Test) {
    const step = STEPS[stepIdx];
    const form = document.querySelector('#stepForm');
    const body = form ? Object.fromEntries(new FormData(form)) : {};
    for (const k of ['amount_usd', 'term_months', 'interest_rate_pct', 'proposed_emi', 'valuation_usd', 'installment_no']) {
      if (body[k] !== undefined && body[k] !== '') body[k] = Number(body[k]);
    }
    if (body.perfected !== undefined) body.perfected = body.perfected === 'true';

    try {
      if (step.no === 1 && !selectedLoanId) {
        const res = await CCMApi.post('/lifecycle/steps/1-origination', body);
        selectedLoanId = res.loan_id;
        toast(`Created loan ${selectedLoanId}`);
      } else {
        if (!selectedLoanId) { toast('Select or create a loan first', true); return; }
        await CCMApi.post(`/lifecycle/loans/${selectedLoanId}/steps/${step.slug}`, body);
        toast(`Step ${step.no} (${step.title}) completed`);
      }
      await load();
      render();
    } catch (e) {
      toast((is403Test ? 'Expected 403/409: ' : '') + e.message, true);
    }
  }

  async function syncNow() {
    if (CCMApi.isOffline()) { toast('Turn off Offline Mode before syncing', true); return; }
    const q = CCMQueue.all();
    if (!q.length) { toast('Offline queue is empty'); return; }
    try {
      const events = q.map(x => ({ idempotency_key: x.event_id, type: x.type, payload: x.payload }));
      const r = await CCMApi.post('/sync/events', { events });
      const results = r.results || [];
      const syncedCount = results.filter(x => x.status === 'synced').length;
      const dupCount = results.filter(x => x.status === 'duplicate').length;
      CCMQueue.remove(q.map(x => x.event_id));
      toast(`Sync complete · ${syncedCount} synced · ${dupCount} duplicate`);
      await load();
      render();
    } catch (e) { toast(e.message, true); }
  }

  async function login(name, password) {
    try {
      const r = await CCMApi.login({ username: name, password });
      localStorage.setItem('ccm.token', r.token);
      user = r.user;
      await load();
      render();
    } catch (e) { toast(e.message, true); }
  }

  root.addEventListener('click', e => {
    const b = e.target.closest('.demo');
    if (b) login(b.dataset.user, 'ccm2026');
  });
  root.addEventListener('submit', e => {
    if (e.target.id === 'loginForm') {
      e.preventDefault();
      const d = Object.fromEntries(new FormData(e.target));
      login(d.username, d.password);
    }
  });

  (async () => {
    if (localStorage.getItem('ccm.theme')) document.documentElement.dataset.theme = localStorage.getItem('ccm.theme');
    try { demoUsers = await CCMApi.demoUsers(); } catch {}
    if (localStorage.getItem('ccm.token')) {
      try { user = await CCMApi.me(); await load(); } catch { localStorage.removeItem('ccm.token'); }
    }
    render();
  })();
})();
