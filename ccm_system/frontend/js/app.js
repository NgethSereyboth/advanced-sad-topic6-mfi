(() => {
  const root = document.querySelector('#root');
  const KHR_RATE = 4100;
  const STEPS = [
    { no: 1, slug: '1-origination', title: 'Origination & Application', owner: 'maker', swimlane: 'Relationship Manager', track: 'business_credit' },
    { no: 2, slug: '2-kyc', title: 'KYC & CIF Synchronization', owner: 'maker', swimlane: 'Relationship Manager', track: 'business_credit' },
    { no: 3, slug: '3-bureau-aml', title: 'CBC Bureau & AML Screening', owner: 'checker', swimlane: 'Credit Analyst & Compliance', track: 'business_credit' },
    { no: 4, slug: '4-appraisal', title: 'Credit Appraisal & Credit Memo', owner: 'maker', swimlane: 'Credit Analyst & Compliance', track: 'business_credit' },
    { no: 5, slug: '5-approval', title: 'Credit Decision (Approve / Decline)', owner: 'checker', swimlane: 'Credit Committee', track: 'business_credit' },
    { no: 6, slug: '6-offer-agreement', title: 'Offer & Loan Agreement', owner: 'maker', swimlane: 'Loan Ops & Legal', track: 'business_credit' },
    { no: 7, slug: '7-collateral', title: 'Collateral Set-up (Title, Lien)', owner: 'maker', swimlane: 'Loan Ops & Legal', track: 'business_credit' },
    { no: 8, slug: '8-booking', title: 'FLEXCUBE Loan Booking & Account Link', owner: 'checker', swimlane: 'FLEXCUBE Core Banking', track: 'operations_core' },
    { no: 9, slug: '9-disbursement', title: 'CP Check, Disbursement & GL Entries', owner: 'checker', swimlane: 'Loan Ops / FLEXCUBE', track: 'operations_core' },
    { no: 10, slug: '10-repayment', title: 'Repayment & EOD Allocation', owner: 'maker', swimlane: 'FLEXCUBE Core Banking', track: 'operations_core' },
    { no: 11, slug: '11-monitoring', title: 'DPD Aging & NBC Provisioning', owner: 'checker', swimlane: 'Credit Analyst & Compliance', track: 'operations_core' },
    { no: 12, slug: '12-close-recover', title: 'Close & Release Collateral / Recover', owner: 'checker', swimlane: 'Loan Ops, Legal & Recovery', track: 'operations_core' }
  ];
  const NAV = ['dashboard', 'lifecycle', 'borrowers', 'accounts', 'offline', 'repayments', 'strategies', 'reports'];

  let page = 'dashboard';
  let user = null;
  let demoUsers = [];
  let branches = [];
  let loans = [];
  let loanDetail = null;
  let selectedLoanId = '';
  let stepIdx = 0;
  let borrowers = [];
  let accounts = [];
  let glEntries = [];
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
    const [s, b, a, gl, l, g, r, br, st, rep, al, av] = await Promise.allSettled([
      CCMApi.get('/dashboard/stats'),
      CCMApi.get('/borrowers'),
      CCMApi.get('/accounts'),
      CCMApi.get('/gl/entries'),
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
    accounts = a.status === 'fulfilled' ? (a.value || []) : [];
    glEntries = gl.status === 'fulfilled' ? (gl.value || []) : [];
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
      ['Authorized CASA', String(stats.authorized_accounts_count ?? accounts.filter(x => x.auth_status === 'Authorized').length)],
      ['GL Postings', String(stats.gl_entries_count ?? glEntries.length)]
    ];
    const brRows = (stats.branch_breakdown || []).map(x =>
      `<tr><td>${esc(x.branch_id)}</td><td class="num">${x.loans || 0}</td><td class="num">${money(x.portfolio_usd || 0)}</td></tr>`
    ).join('');
    const audRows = (stats.recent_audit || []).slice(0, 6).map(x =>
      `<tr><td class="mono">${esc(x.event_type)}</td><td>${esc(x.entity_id)}</td><td>${esc(x.actor_id)}</td></tr>`
    ).join('');
    return `<div class="eyebrow">Portfolio overview · ${currency} · NBC & FLEXCUBE</div><h1>${CCM_I18N.t('dashboard')}</h1>
      <div class="grid kpis">${kpis.map(([a, b]) => `<article class="card kpi"><label>${a}</label><strong>${esc(b)}</strong></article>`).join('')}</div>
      <div class="grid two">
        ${table('Branch breakdown', ['Branch', 'Loans', `Portfolio (${currency})`], brRows)}
        ${table('Recent audit events', ['Event', 'Entity', 'Actor'], audRows)}
      </div>`;
  }

  function stepFormHtml(step, l, b, loanAccs) {
    const n = step.no;
    if (n === 1) {
      const brOpts = borrowers.map(x => [x.borrower_id, `${x.full_name} (CIF ${x.cif_no || '—'})`]);
      const accOpts = [['', '— Link at Step 8 (or select CASA now) —'], ...accounts.map(a => [a.account_no, `${a.account_no} · ${a.customer_name || a.borrower_id} (${a.auth_status})`])];
      const strats = (strategiesData.strategies?.length ? strategiesData.strategies : ['StandardDTI', 'GroupGuaranteeDTI', 'SeasonalCashFlowDTI']).map(s => [s, s]);
      return formFields([
        selectField('Borrower / CIF', 'borrower_id', brOpts, l.borrower_id || ''),
        field('Amount (USD)', 'amount_usd', l.amount_usd || 1200, 'number'),
        field('Term (months)', 'term_months', l.term_months || 12, 'number'),
        field('Interest rate (%, NBC cap ≤18%)', 'interest_rate_pct', l.interest_rate_pct || 18, 'number', 'max="18" step="0.1"'),
        selectField('Repayment method', 'repayment_method', [['declining', 'Declining Balance'], ['flat', 'Flat Rate'], ['seasonal', 'Seasonal']], l.repayment_method || 'declining'),
        selectField('Scoring strategy', 'scoring_strategy', strats, l.scoring_strategy || 'StandardDTI'),
        selectField('Settlement bank account (STDCUSAC)', 'settlement_account_no', accOpts, l.settlement_account_no || '')
      ]);
    }
    if (n === 4) {
      const estEmi = Math.round(((Number(l.amount_usd) || 1000) / (Number(l.term_months) || 12)) * 1.15);
      return formFields([
        field('Proposed monthly EMI (USD)', 'proposed_emi', estEmi, 'number'),
        field('Credit memo & cashflow notes', 'notes', 'Cash flow & household capacity verified')
      ]) + (l.dti_ratio != null ? `<p class="statusline" style="margin-top:10px">Current DTI: <strong>${l.dti_ratio}</strong> · DSCR: <strong>${l.dscr_ratio}</strong> · Risk Band: <strong>${esc(l.risk_band || '—')}</strong></p>` : '');
    }
    if (n === 5) {
      return formFields([
        selectField('Credit Committee Decision', 'decision', [['approve', 'Approve Loan'], ['decline', 'Decline & Send Notice']], 'approve'),
        field('Decision / decline reason', 'decline_reason', l.decline_reason || 'Meets NBC & CCM credit policy')
      ]);
    }
    if (n === 6) {
      return formFields([
        selectField('Customer accepted & signed offer', 'customer_accepted', [['true', 'Yes — Customer Signed'], ['false', 'No — Pending Signature']], 'true'),
        field('Agreement reference / notes', 'notes', 'Loan offer & repayment schedule signed by customer')
      ]);
    }
    if (n === 7) {
      return formFields([
        selectField('Collateral type', 'collateral_type', [['land_title', 'Hard/Soft Land Title (LMAP)'], ['guarantee', 'Solidarity Group Guarantee'], ['chattel', 'Equipment / Chattel']], 'land_title'),
        field('Valuation (USD)', 'valuation_usd', Math.round((Number(l.amount_usd) || 1000) * 1.5), 'number'),
        field('Lien / document reference', 'document_ref', 'DOC-KH-2026-01'),
        selectField('Perfected', 'perfected', [['true', 'Yes — Lien Perfected'], ['false', 'No']], 'true')
      ]);
    }
    if (n === 8) {
      const accOpts = loanAccs.length
        ? loanAccs.map(a => [a.account_no, `${a.account_no} · ${a.currency} · ${a.auth_status} (${money(a.balance_usd)})`])
        : [['', '— No CASA account found for borrower (Open in Bank Accounts) —']];
      return formFields([
        selectField('Linked Settlement Bank Account (STDCUSAC)', 'settlement_account_no', accOpts, l.settlement_account_no || (loanAccs.find(a => a.auth_status === 'Authorized')?.account_no || '')),
        field('FLEXCUBE booking notes', 'notes', 'Booked in FLEXCUBE CLDACCNT with Maker-Checker control')
      ]) + (loanAccs.length ? `<div class="toolbar" style="margin-top:8px"><button type="button" class="btn quiet" id="verifyLinkBtn">Verify Settlement Account Link</button><span id="verifyLinkStatus" class="muted"></span></div>` : '');
    }
    if (n === 9) {
      return formFields([
        selectField('CP: KYC & CIF Verified', 'cp_kyc_ok', [['true', 'Verified'], ['false', 'Incomplete']], 'true'),
        selectField('CP: Offer & Agreement Signed', 'cp_offer_signed', [['true', 'Verified'], ['false', 'Incomplete']], 'true'),
        selectField('CP: Collateral Perfected', 'cp_collateral_perfected', [['true', 'Verified'], ['false', 'Incomplete']], 'true'),
        selectField('CP: Settlement Bank Account Verified', 'cp_account_verified', [['true', 'Verified'], ['false', 'Incomplete']], 'true'),
        field('Disbursement & GL notes', 'notes', 'All Conditions Precedent cleared; funds disbursed to linked CASA')
      ]);
    }
    if (n === 10) {
      return formFields([
        field('Installment #', 'installment_no', 1, 'number'),
        field('Amount (USD)', 'amount_usd', 100, 'number'),
        selectField('Channel', 'channel', [['casa_auto_debit', 'Linked CASA Auto-Debit'], ['bakong_khqr', 'Bakong KHQR'], ['wing', 'Wing / Mobile'], ['aba', 'ABA Bank'], ['cash', 'Branch Cash']], 'casa_auto_debit'),
        field('Reference #', 'reference_no', 'TXN-KH-2026-001')
      ]);
    }
    if (n === 11) {
      return formFields([
        field('Days Past Due (DPD)', 'dpd_days', l.dpd_days ?? 0, 'number', 'min="0"'),
        field('Monitoring & aging notes', 'notes', 'NBC 5-tier classification & impairment provisioning check')
      ]) + `<p class="statusline" style="margin-top:10px">NBC Grade: <strong>${esc(l.nbc_classification || 'Normal')}</strong> · Provision: <strong>${l.provision_rate_pct ?? 1}% (${money(l.provision_amount_usd || 0)})</strong> · Interest in Suspense: <strong>${l.interest_in_suspense ? 'YES (NPL)' : 'NO'}</strong></p>`;
    }
    if (n === 12) {
      return formFields([
        selectField('Final status', 'status', [['closed', 'Closed (Paid in Full — Release Collateral)'], ['recovered', 'Recovered / Settled']], 'closed'),
        field('Closure & collateral release notes', 'notes', 'All installments settled; collateral lien released')
      ]);
    }
    return formFields([
      field(`${step.title} notes`, 'notes', `Completed ${step.title} verification`)
    ]);
  }

  function lifecycle() {
    const l = loanDetail?.loan || {};
    const b = loanDetail?.borrower || {};
    const loanAccs = loanDetail?.accounts || [];
    const wf = loanDetail?.workflow || [];
    const schedules = loanDetail?.schedules || [];
    const loanGl = loanDetail?.gl_entries || [];
    const step = STEPS[stepIdx];
    const wfRow = wf.find(w => w.step_no === step.no);
    const isCompleted = wfRow?.status === 'completed';
    const wrongOwner = step.owner === 'maker' ? 'uw.dara' : 'fco.sokha';
    const rightOwner = step.owner === 'maker' ? 'fco.sokha' : 'uw.dara';

    return `<div class="eyebrow">BRED / FLEXCUBE 12-STEP WORKFLOW · ${esc(l.loan_id || 'New Loan')} · ${esc(l.status || 'new')}</div>
      <h1>${CCM_I18N.t('lifecycle')}</h1>
      <div class="toolbar">
        <select id="loanSelect" aria-label="Select loan">
          <option value="">— New Loan (Step 1) —</option>
          ${loans.map(x => `<option value="${esc(x.loan_id)}" ${x.loan_id === selectedLoanId ? 'selected' : ''}>${esc(x.loan_id)} · ${money(x.amount_usd)} · Step ${x.current_step}/12 (${esc(x.status)})</option>`).join('')}
        </select>
        <button type="button" class="btn primary" id="newLoanBtn">New Loan (Step 1)</button>
      </div>
      ${l.status === 'declined' ? `<div class="card" style="border-color:var(--danger,#b91c1c);margin-bottom:14px"><strong>DECLINE NOTICE SENT TO CUSTOMER:</strong> ${esc(l.decline_reason || 'Declined at Credit Committee (Step 5)')}</div>` : ''}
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
                  <div class="step-meta">${s.owner.toUpperCase()} · ${s.swimlane} · ${esc(st)}</div>
                </div>
              </div>`;
          }).join('')}
        </div>
        <div class="card">
          <div class="eyebrow">STEP ${step.no} / 12 · ${step.swimlane.toUpperCase()} · OWNER: ${step.owner.toUpperCase()} · STATUS: ${esc(wfRow?.status || 'pending').toUpperCase()}</div>
          <h2>${step.title}</h2>
          ${selectedLoanId ? `<p class="statusline" style="margin-bottom:12px">Borrower: <strong>${esc(b.full_name || l.borrower_id)}</strong> (CIF <strong class="mono">${esc(l.cif_no || b.cif_no || '—')}</strong>) · Principal: <strong>${money(l.amount_usd)}</strong> · Linked CASA: <strong class="mono">${esc(l.settlement_account_no || '—')}</strong> · FLEXCUBE: <strong class="mono">${esc(l.flexcube_account_no || '—')}</strong></p>` : ''}
          <form id="stepForm">${stepFormHtml(step, l, b, loanAccs)}</form>
          <div class="toolbar" style="margin-top:16px">
            <button type="button" class="btn primary" id="submitStep">${step.no === 1 && !selectedLoanId ? 'Create Loan (Step 1)' : isCompleted ? `Re-submit Step ${step.no}` : `Submit Step ${step.no}`}</button>
            <button type="button" class="btn" id="nextStep">Next: ${STEPS[Math.min(stepIdx + 1, 11)].title} →</button>
            <button type="button" class="btn quiet" id="switchRole" data-target-user="${rightOwner}">Switch to ${rightOwner} (${step.owner})</button>
            <button type="button" class="btn quiet" id="test403" data-wrong-user="${wrongOwner}">Test 403 (${wrongOwner})</button>
          </div>
          ${schedules.length ? `<div style="margin-top:18px">${table('Amortization schedule', ['#', 'Due Date', `Principal (${currency})`, `Interest (${currency})`, `Total (${currency})`, `Paid (${currency})`, 'Status'], schedules.map(s => `<tr><td>${s.installment_no}</td><td>${esc(s.due_date)}</td><td class="num">${money(s.principal_usd)}</td><td class="num">${money(s.interest_usd)}</td><td class="num">${money(s.total_due_usd)}</td><td class="num">${money(s.paid_usd)}</td><td><span class="badge">${esc(s.status)}</span></td></tr>`).join(''))}</div>` : ''}
          ${loanGl.length ? `<div style="margin-top:18px">${table('FLEXCUBE Double-Entry GL Journal', ['Event', 'Debit GL', 'Credit GL', `Amount (${currency})`, 'Narration'], loanGl.map(g => `<tr><td class="mono">${esc(g.event_code)}</td><td class="mono">${esc(g.dr_gl_code)} ${esc(g.dr_gl_name)}</td><td class="mono">${esc(g.cr_gl_code)} ${esc(g.cr_gl_name)}</td><td class="num">${money(g.amount_usd)}</td><td>${esc(g.narration)}</td></tr>`).join(''))}</div>` : ''}
        </div>
      </div>`;
  }

  function borrowersView() {
    const bRows = borrowers.map(x => {
      const canAuth = x.auth_status !== 'Authorized';
      return `<tr>
        <td>${esc(x.full_name)}</td>
        <td class="mono">${esc(x.cif_no || '—')}</td>
        <td>${esc(x.customer_type || 'Individual')}</td>
        <td>${esc(x.branch_id)}</td>
        <td class="num">${money(x.monthly_income_usd)}</td>
        <td><span class="badge">${esc(x.kyc_status)}</span></td>
        <td><span class="badge">${esc(x.auth_status || 'Unauthorized')}</span></td>
        <td>
          ${x.kyc_status !== 'verified' ? `<button type="button" class="btn quiet verify-kyc" data-id="${esc(x.borrower_id)}">Verify KYC</button>` : ''}
          ${canAuth ? `<button type="button" class="btn quiet auth-cif" data-id="${esc(x.borrower_id)}">Authorize CIF</button>` : '—'}
        </td>
      </tr>`;
    }).join('');
    const gRows = groups.map(x =>
      `<tr><td>${esc(x.group_name)}</td><td class="mono">${esc(x.group_id)}</td><td>${esc(x.branch_id)}</td><td class="num">${x.member_count || 0}</td><td><span class="badge">${esc(x.status)}</span></td></tr>`
    ).join('');
    return `<div class="eyebrow">FLEXCUBE STDCIF · CUSTOMER & CIF MAINTENANCE</div><h1>${CCM_I18N.t('borrowers')}</h1>
      <div class="toolbar">
        <input id="search" placeholder="Search borrowers or CIF..." aria-label="Search borrowers">
        <button type="button" class="btn primary" id="newBorrower">New Customer CIF (STDCIF)</button>
        <button type="button" class="btn" id="newGroup">Create Group</button>
      </div>
      <div class="grid two">
        ${table('Customer CIF Directory', ['Name', 'CIF No', 'Type', 'Branch', `Income (${currency})`, 'KYC', 'Auth', 'Action'], bRows)}
        ${table('Solidarity groups', ['Group Name', 'ID', 'Branch', 'Members', 'Status'], gRows)}
      </div>`;
  }

  function accountsView() {
    const aRows = accounts.map(a => {
      const canAuth = a.auth_status !== 'Authorized';
      return `<tr>
        <td class="mono">${esc(a.account_no)}</td>
        <td class="mono">${esc(a.cif_no)}</td>
        <td>${esc(a.customer_name || a.borrower_id)}</td>
        <td>${esc(a.account_class)}</td>
        <td>${esc(a.currency)}</td>
        <td class="num">${money(a.balance_usd)}</td>
        <td>${esc(a.nominee_name || '—')}</td>
        <td>${a.standing_instruction ? 'Auto-Debit' : 'Manual'}</td>
        <td><span class="badge">${esc(a.auth_status)}</span></td>
        <td>
          ${canAuth ? `<button type="button" class="btn quiet auth-acc" data-id="${esc(a.account_id)}">Authorize</button>` : `<button type="button" class="btn quiet dep-acc" data-id="${esc(a.account_id)}">+$100</button>`}
          <button type="button" class="btn quiet ver-acc" data-no="${esc(a.account_no)}" data-bid="${esc(a.borrower_id)}">Verify</button>
        </td>
      </tr>`;
    }).join('');
    return `<div class="eyebrow">FLEXCUBE STDCUSAC · CUSTOMER ACCOUNTS MAINTENANCE</div><h1>${CCM_I18N.t('accounts')}</h1>
      <div class="toolbar">
        <input id="search" placeholder="Search account #, CIF, or customer..." aria-label="Search accounts">
        <button type="button" class="btn primary" id="newAccountBtn">Open Bank Account (STDCUSAC)</button>
      </div>
      ${table('Customer Settlement & CASA Accounts', ['Account No', 'CIF No', 'Customer', 'Class', 'Ccy', `Balance (${currency})`, 'Nominee', 'SI', 'Auth', 'Actions'], aRows)}`;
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
          <p class="muted" style="margin-top:10px">NBC Prakas Ceiling: <strong>18.0% p.a. max</strong> enforced at Step 1 Origination.</p>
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
    const logRows = auditLogs.slice().reverse().slice(0, 15).map(x =>
      `<tr><td class="num">${x.log_id}</td><td class="mono">${esc(x.event_type)}</td><td>${esc(x.entity_id)}</td><td>${esc(x.actor_id)}</td><td class="mono">${esc(String(x.entry_hash || '').slice(0, 14))}…</td></tr>`
    ).join('');
    const glRows = glEntries.slice(0, 15).map(g =>
      `<tr><td class="mono">${esc(g.event_code)}</td><td class="mono">${esc(g.loan_id || g.account_no || '—')}</td><td class="mono">${esc(g.dr_gl_code)}</td><td class="mono">${esc(g.cr_gl_code)}</td><td class="num">${money(g.amount_usd)}</td></tr>`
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
        ${table('FLEXCUBE Double-Entry GL Journal', ['Event', 'Ref', 'Dr GL', 'Cr GL', `Amount (${currency})`], glRows)}
      </div>
      <div style="margin-top:16px">
        ${user.role === 'admin' ? table('User Management (Admin)', ['Username', 'Name', 'Role', 'Lifecycle', 'Branch', 'Status'], userRows) : `<article class="card"><h2>User Management</h2><p class="muted">Sign in as <strong>admin.kosal</strong> to manage users.</p></article>`}
      </div>`;
  }

  function view() {
    if (page === 'dashboard') return dashboard();
    if (page === 'lifecycle') return lifecycle();
    if (page === 'borrowers') return borrowersView();
    if (page === 'accounts') return accountsView();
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
    document.querySelector('#verifyLinkBtn')?.addEventListener('click', async () => {
      const sel = document.querySelector('#stepForm [name="settlement_account_no"]')?.value;
      const stEl = document.querySelector('#verifyLinkStatus');
      if (!sel) { if (stEl) stEl.textContent = 'No account selected'; return; }
      try {
        const res = await CCMApi.get(`/accounts/${encodeURIComponent(sel)}/verify?borrower_id=${encodeURIComponent(loanDetail?.loan?.borrower_id || '')}`);
        if (stEl) stEl.textContent = res.verified ? 'VERIFIED & AUTHORIZED' : `FAILED: ${res.reason}`;
        toast(res.verified ? 'Settlement account verified' : `Verification failed: ${res.reason}`, !res.verified);
      } catch (e) { toast(e.message, true); }
    });

    // Borrowers & CIF
    document.querySelector('#search')?.addEventListener('input', e => {
      const q = e.target.value.toLowerCase();
      document.querySelectorAll('tbody tr').forEach(r => { r.hidden = !r.textContent.toLowerCase().includes(q); });
    });
    document.querySelectorAll('.verify-kyc').forEach(b => b.onclick = async () => {
      try { await CCMApi.patch(`/borrowers/${b.dataset.id}/kyc`, { kyc_status: 'verified' }); toast('KYC verified'); await load(); render(); } catch (e) { toast(e.message, true); }
    });
    document.querySelectorAll('.auth-cif').forEach(b => b.onclick = async () => {
      try { await CCMApi.post(`/borrowers/${b.dataset.id}/authorize`, {}); toast('CIF Authorized'); await load(); render(); } catch (e) { toast(e.message, true); }
    });
    document.querySelector('#newBorrower')?.addEventListener('click', () => modal('New Customer CIF (STDCIF)', [
      selectField('Customer Type', 'customer_type', [['Individual', 'Individual'], ['Corporate', 'Corporate']]),
      selectField('Category', 'customer_category', [['INDIV', 'INDIV'], ['SME', 'SME'], ['GROUP', 'GROUP']]),
      field('Full name', 'full_name'), field('Nationality', 'nationality', 'KH'),
      field('National ID / Passport', 'national_id'), field('Phone', 'phone'),
      field('Branch', 'branch_id', 'BR-PP'), field('Monthly income (USD)', 'monthly_income_usd', 800, 'number'), field('Monthly expense (USD)', 'monthly_expense_usd', 250, 'number')
    ], '/borrowers'));
    document.querySelector('#newGroup')?.addEventListener('click', () => modal('Create Solidarity Group', [
      field('Group name', 'group_name'), field('Branch', 'branch_id', 'BR-PP')
    ], '/groups'));

    // Bank Accounts (STDCUSAC)
    document.querySelector('#newAccountBtn')?.addEventListener('click', () => modal('Open Customer Bank Account (STDCUSAC)', [
      selectField('Customer / CIF', 'borrower_id', borrowers.map(x => [x.borrower_id, `${x.full_name} (CIF ${x.cif_no || '—'})`])),
      selectField('Account Class', 'account_class', [['SAV_KH', 'SAV_KH (Savings)'], ['LOAN_SETTLE', 'LOAN_SETTLE (Settlement)'], ['CUR_USD', 'CUR_USD (Current)']]),
      selectField('Currency', 'currency', [['USD', 'USD'], ['KHR', 'KHR']]),
      field('Opening Balance (USD)', 'opening_balance_usd', 250, 'number'),
      field('Nominee Name', 'nominee_name', 'Family Nominee'),
      field('Nominee Relationship', 'nominee_relationship', 'Spouse'),
      selectField('Standing Instruction (Auto-Debit)', 'standing_instruction', [['true', 'Yes — Auto-Debit Enabled'], ['false', 'No']])
    ], '/accounts'));
    document.querySelectorAll('.auth-acc').forEach(b => b.onclick = async () => {
      try { await CCMApi.post(`/accounts/${b.dataset.id}/authorize`, {}); toast('Bank account authorized'); await load(); render(); } catch (e) { toast(e.message, true); }
    });
    document.querySelectorAll('.dep-acc').forEach(b => b.onclick = async () => {
      try { await CCMApi.post(`/accounts/${b.dataset.id}/deposit`, { amount_usd: 100 }); toast('Deposited $100 to CASA'); await load(); render(); } catch (e) { toast(e.message, true); }
    });
    document.querySelectorAll('.ver-acc').forEach(b => b.onclick = async () => {
      try {
        const res = await CCMApi.get(`/accounts/${encodeURIComponent(b.dataset.no)}/verify?borrower_id=${encodeURIComponent(b.dataset.bid)}`);
        toast(res.verified ? `Account ${b.dataset.no} VERIFIED` : `Verification failed: ${res.reason}`, !res.verified);
      } catch (e) { toast(e.message, true); }
    });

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
      selectField('Channel', 'channel', [['casa_auto_debit', 'CASA Auto-Debit'], ['bakong_khqr', 'Bakong KHQR'], ['wing', 'Wing'], ['aba', 'ABA'], ['cash', 'Cash']], 'wing')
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
      for (const k of ['monthly_income_usd', 'monthly_expense_usd', 'opening_balance_usd', 'amount_usd', 'installment_no']) if (v[k] !== undefined) v[k] = Number(v[k]);
      if (v.standing_instruction !== undefined) v.standing_instruction = v.standing_instruction === 'true';
      try { await CCMApi.post(path, v); toast('Saved'); await load(); render(); } catch (e) { toast(e.message, true); }
    }
  }

  async function submitStep(is403Test) {
    const step = STEPS[stepIdx];
    const form = document.querySelector('#stepForm');
    const body = form ? Object.fromEntries(new FormData(form)) : {};
    for (const k of ['amount_usd', 'term_months', 'interest_rate_pct', 'proposed_emi', 'valuation_usd', 'installment_no', 'dpd_days']) {
      if (body[k] !== undefined && body[k] !== '') body[k] = Number(body[k]);
    }
    for (const k of ['perfected', 'customer_accepted', 'cp_kyc_ok', 'cp_offer_signed', 'cp_collateral_perfected', 'cp_account_verified']) {
      if (body[k] !== undefined) body[k] = body[k] === 'true';
    }

    try {
      if (step.no === 1 && !selectedLoanId) {
        const res = await CCMApi.post('/lifecycle/steps/1-origination', body);
        selectedLoanId = res.loan_id;
        toast(`Created loan ${selectedLoanId}`);
      } else {
        if (!selectedLoanId) { toast('Select or create a loan first', true); return; }
        const res = await CCMApi.post(`/lifecycle/loans/${selectedLoanId}/steps/${step.slug}`, body);
        toast(res.status === 'declined' ? 'Loan declined — notice sent' : `Step ${step.no} (${step.title}) completed`);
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
