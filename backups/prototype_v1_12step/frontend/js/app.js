/* ==========================================================================
   12-Step Loan Lifecycle Wizard Controller (Maker / Checker)
   ========================================================================== */
(function () {
  'use strict';

  const STEPS = [
    { num: 1, title: 'Origination', sub: 'Branch, RM, digital lead', track: 'risk', owner: 'Maker' },
    { num: 2, title: 'Application & KYC', sub: 'Docs, profile, consent', track: 'risk', owner: 'Maker' },
    { num: 3, title: 'Bureau & AML check', sub: 'CBC, AML, blacklist', track: 'risk', owner: 'Checker' },
    { num: 4, title: 'Credit appraisal', sub: 'Cash flow and DSCR', track: 'risk', owner: 'Maker' },
    { num: 5, title: 'Credit approval', sub: 'By authority limit', track: 'risk', owner: 'Checker' },
    { num: 6, title: 'Offer & agreement', sub: 'Terms, signed contract', track: 'ops', owner: 'Maker' },
    { num: 7, title: 'Collateral set-up', sub: 'Valuation, title, lien', track: 'ops', owner: 'Maker' },
    { num: 8, title: 'Account booking', sub: 'FLEXCUBE loan booking', track: 'ops', owner: 'Checker' },
    { num: 9, title: 'Disbursement', sub: 'Funds to borrower', track: 'ops', owner: 'Checker' },
    { num: 10, title: 'Repayment', sub: 'Billing, EOD, collection', track: 'ops', owner: 'Maker' },
    { num: 11, title: 'Monitoring & NPL', sub: 'Aging and provisioning', track: 'risk', owner: 'Checker' },
    { num: 12, title: 'Close or recover', sub: 'Release or enforce', track: 'ops', owner: 'Checker' }
  ];

  const appState = {
    loans: [],
    selectedLoanId: null,
    activeLoan: null,
    activeStep: 1
  };

  const $ = (id) => document.getElementById(id);

  function escapeHtml(val) {
    return String(val == null ? '' : val)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function todayIso() {
    return new Date().toISOString().slice(0, 10);
  }

  function showAlert(message, type = 'info') {
    const region = $('alert-region');
    const footerStatus = $('footer-status');
    if (!message) {
      if (region) {
        region.hidden = true;
        region.textContent = '';
        region.className = 'alert-banner';
      }
      if (footerStatus) {
        footerStatus.textContent = '';
        footerStatus.className = 'footer-status';
      }
      return;
    }

    if (region) {
      region.hidden = false;
      region.className = `alert-banner is-${type}`;
      region.textContent = message;
    }
    if (footerStatus) {
      footerStatus.textContent = message;
      footerStatus.className = `footer-status ${type === 'error' ? 'is-error' : type === 'success' ? 'is-success' : ''}`;
    }
  }

  function setRole(role) {
    const actor = MfiApi.setActiveRole(role);
    document.querySelectorAll('.role-btn').forEach((btn) => {
      btn.setAttribute('aria-pressed', btn.getAttribute('data-role') === actor.role ? 'true' : 'false');
    });
    renderRoleGuard();
    renderFooterActions();
  }

  function getCompletedStep() {
    if (!appState.activeLoan || !appState.activeLoan.workflow) return 0;
    return Number(appState.activeLoan.workflow.completed_step || 0);
  }

  function getMaxUnlockedStep() {
    if (!appState.activeLoan || !appState.activeLoan.workflow) return 1;
    const wf = appState.activeLoan.workflow;
    if (wf.outcome === 'rejected') return Math.max(1, Number(wf.completed_step || 1));
    return Math.min(12, Number(wf.completed_step || 0) + 1);
  }

  function renderRoleGuard() {
    const meta = STEPS[appState.activeStep - 1];
    const actor = MfiApi.getActiveActor();
    const banner = $('role-guard-banner');
    if (!meta || actor.role === meta.owner) {
      banner.hidden = true;
      banner.textContent = '';
      return;
    }
    banner.hidden = false;
    banner.textContent = `Step ${meta.num} (${meta.title}) requires ${meta.owner}. Currently signed in as ${actor.role} (${actor.userId}). Switch to ${meta.owner} below to save this step.`;
  }

  function renderCaseStrip() {
    const strip = $('case-strip');
    const loan = appState.activeLoan;
    if (!loan) {
      strip.hidden = true;
      return;
    }
    strip.hidden = false;
    const wf = loan.workflow || {};
    $('cs-loan-id').textContent = loan.loan_id;
    $('cs-borrower').textContent = loan.borrower_name || 'Applicant Pending (Step 2)';
    $('cs-principal').textContent = `$${Number(loan.principal_amount || 0).toFixed(2)}`;
    $('cs-tenor').textContent = `${loan.term_months || 0} mo`;
    $('cs-status').textContent = String(loan.status || 'draft').toUpperCase();
    $('cs-progress').textContent = `${Number(wf.completed_step || 0)} / 12`;
  }

  function renderFlowchartBar() {
    const rail = $('flowchart-bar');
    const completed = getCompletedStep();
    const maxUnlocked = getMaxUnlockedStep();

    rail.innerHTML = STEPS.map((s) => {
      const isDone = appState.activeLoan != null && s.num <= completed;
      const isLocked = s.num > maxUnlocked;
      const isActive = s.num === appState.activeStep;
      const cls = [
        'flow-step',
        `track-${s.track}`,
        isActive ? 'is-active' : '',
        isDone ? 'is-done' : '',
        isLocked ? 'is-locked' : ''
      ].filter(Boolean).join(' ');
      const numLabel = isDone ? '✓' : String(s.num).padStart(2, '0');
      return `
        <button type="button" class="${cls}" data-step-nav="${s.num}" ${isLocked ? 'disabled' : ''} aria-current="${isActive ? 'step' : 'false'}">
          <span class="flow-num">${numLabel}</span>
          <span class="flow-title">${escapeHtml(s.title)}</span>
          <span class="flow-owner">${escapeHtml(s.owner)}</span>
        </button>
      `;
    }).join('');

    rail.querySelectorAll('[data-step-nav]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const target = Number(btn.getAttribute('data-step-nav'));
        if (target <= getMaxUnlockedStep()) {
          showAlert('');
          appState.activeStep = target;
          renderActiveStep();
        }
      });
    });
  }

  function renderLoanSelector() {
    const sel = $('loan-selector');
    const options = ['<option value="">New Loan (Step 1)</option>'];
    appState.loans.forEach((l) => {
      const comp = l.workflow ? l.workflow.completed_step : 0;
      const label = `${l.loan_id} — ${l.borrower_name || 'Applicant'} ($${Number(l.principal_amount || 0).toFixed(0)} · ${comp}/12)`;
      const selected = l.loan_id === appState.selectedLoanId ? 'selected' : '';
      options.push(`<option value="${escapeHtml(l.loan_id)}" ${selected}>${escapeHtml(label)}</option>`);
    });
    sel.innerHTML = options.join('');
  }

  function renderFooterActions() {
    const step = appState.activeStep;
    const meta = STEPS[step - 1];
    const actor = MfiApi.getActiveActor();
    const completed = getCompletedStep();
    const isCompletedStep = appState.activeLoan != null && step <= completed;
    const isRejected = appState.activeLoan && appState.activeLoan.workflow && appState.activeLoan.workflow.outcome === 'rejected';
    const nextMeta = STEPS[step];

    $('btn-back').disabled = step <= 1;

    const btnPrimary = $('btn-next');
    const btnSecondary = $('btn-secondary-action');

    btnPrimary.disabled = false;
    btnSecondary.hidden = true;
    btnSecondary.onclick = null;
    btnPrimary.onclick = null;

    if (isCompletedStep) {
      if (step < 12 && !isRejected) {
        btnPrimary.textContent = `Next: ${nextMeta.title} →`;
        btnPrimary.onclick = () => {
          showAlert('');
          appState.activeStep = step + 1;
          renderActiveStep();
        };
      } else {
        btnPrimary.textContent = isRejected ? 'Application Rejected' : 'Lifecycle Completed';
        btnPrimary.disabled = true;
      }

      if (step > 1 && actor.role === meta.owner && !isRejected) {
        btnSecondary.hidden = false;
        btnSecondary.textContent = `Update Step ${step}`;
        btnSecondary.onclick = () => handleStepSubmit();
      }
      return;
    }

    // Current actionable step
    if (actor.role !== meta.owner) {
      btnPrimary.textContent = `Switch to ${meta.owner} to Continue`;
      btnPrimary.onclick = () => {
        setRole(meta.owner);
        showAlert(`Switched active role to ${meta.owner}. Ready to submit Step ${step}.`, 'success');
      };

      btnSecondary.hidden = false;
      btnSecondary.textContent = `Submit as ${actor.role} (Test 403)`;
      btnSecondary.onclick = () => handleStepSubmit();
      return;
    }

    btnPrimary.textContent = step < 12
      ? `Save & Next: ${nextMeta.title} →`
      : 'Complete Lifecycle (Finish)';
    btnPrimary.onclick = () => handleStepSubmit();
  }

  function populateStepForms() {
    const loan = appState.activeLoan;
    const wf = loan ? loan.workflow : null;
    const sd = (wf && wf.stage_data) || {};

    const s1 = sd.step_1 || {};
    $('s1-channel').value = s1.channel || 'branch';
    $('s1-branch').value = s1.branch_name || (loan && loan.borrower_province) || 'Phnom Penh Main Branch';
    $('s1-principal').value = s1.principal_amount || (loan && loan.principal_amount) || 1500;
    $('s1-tenor').value = String(s1.term_months || (loan && loan.term_months) || 12);
    $('s1-rate').value = s1.annual_interest_rate != null ? s1.annual_interest_rate : (loan && loan.annual_interest_rate) || 18;
    $('s1-repay-type').value = s1.repayment_type || (loan && loan.repayment_type) || 'declining';
    $('s1-purpose').value = s1.purpose || (loan && loan.purpose) || 'Agricultural equipment & working capital';

    if (!loan) return;

    const s2 = sd.step_2 || {};
    $('s2-fullname').value = s2.full_name || loan.borrower_name || 'Sokha Chan';
    $('s2-nid').value = s2.national_id || loan.borrower_national_id || `KH-${loan.loan_id.slice(-4)}-901`;
    $('s2-phone').value = s2.phone || loan.borrower_phone || '+855 12 889 100';
    $('s2-province').value = s2.province || loan.borrower_province || 'Kampong Cham';
    $('s2-income').value = s2.monthly_income != null ? s2.monthly_income : (loan.borrower_monthly_income || 950);
    $('s2-debt').value = s2.existing_monthly_debt != null ? s2.existing_monthly_debt : (loan.borrower_existing_debt || 40);

    const s3 = sd.step_3 || {};
    $('s3-cbc-score').value = s3.cbc_score || 725;
    $('s3-cbc-status').value = s3.cbc_status || 'clear';
    $('s3-aml').value = s3.aml_status || 'clear';
    $('s3-blacklist').value = s3.blacklist_status || 'clear';
    $('s3-decision').value = s3.decision || 'clear';
    $('s3-notes').value = s3.notes || 'CBC, AML, and blacklist checks passed.';

    const s4 = sd.step_4 || {};
    const inc = s4.gross_monthly_income != null ? s4.gross_monthly_income : (loan.borrower_monthly_income || 650);
    $('s4-income').value = inc;
    $('s4-expenses').value = s4.monthly_expenses != null ? s4.monthly_expenses : Math.round(inc * 0.35);
    $('s4-debt').value = s4.existing_monthly_debt != null ? s4.existing_monthly_debt : (loan.borrower_existing_debt || 40);
    $('s4-strategy').value = s4.strategy_id || loan.strategy_id || 'StandardDTI';
    updateStep4Preview();

    const s5 = sd.step_5 || {};
    const principal = Number(loan.principal_amount || 0);
    const tier = principal <= 1500 ? 'Branch Checker (<= $1,500)' : principal <= 5000 ? 'Senior Checker ($1,501-$5,000)' : 'Credit Committee (> $5,000)';
    $('s5-maker-id').textContent = (wf && wf.maker_id) || loan.maker_id || 'USR-MAKER-01';
    $('s5-tier').textContent = s5.authority_tier || tier;
    const score = loan.latest_score;
    $('s5-metrics').textContent = s4.dscr != null ? `DSCR ${s4.dscr}x · DTI ${s4.dti_ratio}%` : (score ? `DTI ${score.dti_ratio}% (${score.verdict})` : 'Pending');
    $('s5-decision').value = s5.decision || 'approved';
    $('s5-comments').value = s5.comments || `Approved under ${tier}`;

    const s6 = sd.step_6 || {};
    $('s6-rate').value = s6.approved_rate != null ? s6.approved_rate : loan.annual_interest_rate;
    $('s6-fee').value = s6.origination_fee_pct != null ? s6.origination_fee_pct : 1.5;
    $('s6-repay-type').value = s6.repayment_type || loan.repayment_type || 'declining';
    $('s6-contract-ref').value = s6.contract_ref || `CTR-${loan.loan_id}`;
    $('s6-signed-date').value = s6.signed_date || todayIso();

    const s7 = sd.step_7 || {};
    $('s7-asset-type').value = s7.asset_type || 'Land Title / Hard Title';
    $('s7-valuation').value = s7.valuation_amount || Math.round(principal * 1.5);
    $('s7-title-ref').value = s7.title_ref || `TITLE-${loan.loan_id}`;
    $('s7-lien').value = s7.lien_status || 'perfected';

    const s8 = sd.step_8 || {};
    $('s8-fc-acc').value = s8.flexcube_account_no || `FC-${loan.loan_id}`;
    $('s8-gl-code').value = s8.gl_product_code || 'MFI-GL-101';
    $('s8-branch').value = s8.booking_branch || '001-HQ';
    $('s8-value-date').value = s8.value_date || todayIso();

    const s9 = sd.step_9 || {};
    $('s9-channel').value = s9.disbursement_channel || 'BANK_TRANSFER';
    $('s9-ref').value = s9.transfer_ref || `TXN-${loan.loan_id}`;
    $('s9-date').value = s9.disbursement_date || todayIso();
    $('s9-repay-type').value = s9.repayment_type || loan.repayment_type || 'declining';
    renderStep9Schedule(loan);

    renderStep10Schedule(loan);

    const s11 = sd.step_11 || {};
    const overdueCount = (loan.schedule || []).filter((r) => r.status === 'overdue').length;
    $('s11-dpd').value = s11.days_past_due != null ? s11.days_past_due : (overdueCount > 0 ? 95 : 0);
    $('s11-class').value = s11.classification || (overdueCount > 0 ? 'LOSS_NPL' : 'PERFORMING');
    $('s11-notes').value = s11.notes || 'Portfolio aging and provisioning reviewed.';
    $('s11-outstanding').textContent = `$${Number(loan.remaining_principal || 0).toFixed(2)}`;
    updateStep11Preview();

    const s12 = sd.step_12 || {};
    $('s12-status').textContent = String(loan.status).toUpperCase();
    $('s12-outcome').textContent = wf ? wf.outcome : 'in_progress';
    $('s12-completed').textContent = `${wf ? wf.completed_step : 0} / 12`;
    $('s12-resolution').value = s12.resolution || (loan.status === 'defaulted' ? 'recover_enforce' : 'close_release');
    $('s12-ref').value = s12.lien_release_ref || `REL-${loan.loan_id}`;
    $('s12-recovery').value = s12.recovery_amount || 0;
    $('s12-notes').value = s12.notes || 'Final lifecycle closure verified by Checker.';
  }

  function updateStep4Preview() {
    const inc = Number($('s4-income').value || 0);
    const exp = Number($('s4-expenses').value || 0);
    const debt = Number($('s4-debt').value || 0);
    const net = Math.max(0, inc - exp);
    $('s4-net-cf').textContent = `$${net.toFixed(2)}`;
    const loan = appState.activeLoan;
    const principal = loan ? Number(loan.principal_amount || 0) : 1500;
    const tenor = loan ? Number(loan.term_months || 12) : 12;
    const estInstallment = (principal * 1.1) / Math.max(1, tenor);
    const totalService = debt + estInstallment;
    const dscr = totalService > 0 ? net / totalService : 0;
    const dti = inc > 0 ? (totalService / inc) * 100 : 0;
    $('s4-dscr').textContent = `${dscr.toFixed(2)}x`;
    $('s4-dti').textContent = `${dti.toFixed(1)}%`;
  }

  function updateStep11Preview() {
    const dpd = Math.max(0, Number($('s11-dpd').value || 0));
    let bucket = 'Current (0 days)';
    let pct = 1;
    if (dpd > 90) { bucket = '90+ Days (NPL)'; pct = 100; }
    else if (dpd > 60) { bucket = '61–90 Days Past Due'; pct = 50; }
    else if (dpd > 30) { bucket = '31–60 Days Past Due'; pct = 25; }
    else if (dpd > 0) { bucket = '1–30 Days Past Due'; pct = 5; }
    $('s11-bucket').textContent = bucket;
    $('s11-prov-pct').textContent = `${pct}%`;
  }

  function renderStep9Schedule(loan) {
    const wrap = $('s9-schedule-wrap');
    const body = $('s9-schedule-body');
    const rows = (loan && loan.schedule) || [];
    if (!rows.length) {
      wrap.hidden = true;
      return;
    }
    wrap.hidden = false;
    body.innerHTML = rows.slice(0, 6).map((r) => `
      <tr>
        <td class="num">${r.installment_no}</td>
        <td>${escapeHtml(r.due_date)}</td>
        <td class="num">$${Number(r.principal_component).toFixed(2)}</td>
        <td class="num">$${Number(r.interest_component).toFixed(2)}</td>
        <td class="num">$${Number(r.installment_amount).toFixed(2)}</td>
        <td class="num">$${Number(r.balance_after).toFixed(2)}</td>
      </tr>
    `).join('') + (rows.length > 6 ? `<tr><td colspan="6" class="empty-cell">...and ${rows.length - 6} more installments</td></tr>` : '');
  }

  function renderStep10Schedule(loan) {
    $('s10-total-payable').textContent = `$${Number(loan.total_payable || 0).toFixed(2)}`;
    $('s10-total-paid').textContent = `$${Number(loan.total_paid || 0).toFixed(2)}`;
    $('s10-outstanding').textContent = `$${Number(loan.outstanding_balance || 0).toFixed(2)}`;
    const rows = loan.schedule || [];
    const nextUnpaid = rows.find((r) => r.status !== 'paid');
    if (nextUnpaid) {
      $('s10-inst-no').value = nextUnpaid.installment_no;
      $('s10-amount').value = (Number(nextUnpaid.installment_amount) - Number(nextUnpaid.paid_amount)).toFixed(2);
    }
    $('s10-schedule-body').innerHTML = rows.length
      ? rows.map((r) => `
        <tr>
          <td class="num">${r.installment_no}</td>
          <td>${escapeHtml(r.due_date)}</td>
          <td class="num">$${Number(r.installment_amount).toFixed(2)}</td>
          <td class="num">$${Number(r.paid_amount).toFixed(2)}</td>
          <td><span class="badge ${r.status === 'paid' ? 'badge-emerald' : r.status === 'overdue' ? 'badge-crimson' : 'badge-neutral'}">${escapeHtml(r.status.toUpperCase())}</span></td>
        </tr>
      `).join('')
      : '<tr><td colspan="5" class="empty-cell">No schedule generated yet. Complete Step 9 first.</td></tr>';
  }

  function renderActiveStep() {
    const meta = STEPS[appState.activeStep - 1];
    const header = $('step-card-header');
    header.className = `dossier-header track-${meta.track}`;
    $('step-kicker').textContent = `Step ${meta.num} of 12 · ${meta.track === 'risk' ? 'Business & Credit Risk' : 'Operations & Core Banking'}`;
    $('step-title').textContent = meta.title;
    $('step-subtitle').textContent = meta.sub;
    $('step-owner-badge').textContent = `Owner: ${meta.owner}`;

    document.querySelectorAll('.step-page').forEach((el) => {
      el.hidden = Number(el.getAttribute('data-step')) !== appState.activeStep;
    });

    renderCaseStrip();
    renderFlowchartBar();
    renderRoleGuard();
    populateStepForms();
    renderFooterActions();
  }

  async function refreshLoans(selectId, { startNew = false } = {}) {
    appState.loans = await MfiApi.listLifecycleLoans();
    if (startNew) {
      appState.selectedLoanId = null;
      appState.activeLoan = null;
      appState.activeStep = 1;
    } else if (selectId) {
      appState.selectedLoanId = selectId;
      appState.activeLoan = appState.loans.find((l) => l.loan_id === selectId) || null;
      appState.activeStep = appState.activeLoan && appState.activeLoan.workflow
        ? Number(appState.activeLoan.workflow.current_step || 1)
        : 1;
    } else {
      appState.selectedLoanId = null;
      appState.activeLoan = null;
      appState.activeStep = 1;
    }
    renderLoanSelector();
    renderActiveStep();
  }

  function validateVisibleStep() {
    const activePage = document.querySelector(`.step-page[data-step="${appState.activeStep}"]`);
    if (!activePage) return true;
    const inputs = activePage.querySelectorAll('input, select, textarea');
    for (const el of inputs) {
      if (!el.checkValidity()) {
        el.reportValidity();
        return false;
      }
    }
    return true;
  }

  async function handleStepSubmit() {
    showAlert('');
    if (!validateVisibleStep()) {
      showAlert('Please complete all required fields before continuing.', 'warning');
      return;
    }
    const step = appState.activeStep;
    try {
      let updated;
      if (step === 1) {
        updated = await MfiApi.submitStep1({
          channel: $('s1-channel').value,
          branch_name: $('s1-branch').value,
          principal_amount: Number($('s1-principal').value),
          term_months: Number($('s1-tenor').value),
          annual_interest_rate: Number($('s1-rate').value),
          repayment_type: $('s1-repay-type').value,
          purpose: $('s1-purpose').value
        });
        await refreshLoans(updated.loan_id);
        showAlert(`Step 1 saved (${updated.loan_id}). Ready for Step 2.`, 'success');
      } else {
        const loanId = appState.selectedLoanId;
        if (!loanId) {
          showAlert('Please complete Step 1 Origination first.', 'error');
          return;
        }
        const payload = buildStepPayload(step);
        updated = await MfiApi.submitStep(loanId, step, payload);
        await refreshLoans(updated.loan_id);
        showAlert(`Step ${step} (${STEPS[step - 1].title}) saved.`, 'success');
      }
    } catch (err) {
      showAlert(err.message || 'Step submission failed.', 'error');
    }
  }

  function buildStepPayload(step) {
    switch (step) {
      case 2:
        return {
          full_name: $('s2-fullname').value,
          national_id: $('s2-nid').value,
          phone: $('s2-phone').value,
          province: $('s2-province').value,
          monthly_income: Number($('s2-income').value),
          existing_monthly_debt: Number($('s2-debt').value),
          docs_verified: {
            id_card: $('s2-doc-id').checked,
            income_proof: $('s2-doc-income').checked,
            residence_cert: $('s2-doc-residence').checked
          },
          consent_signed: $('s2-consent').checked
        };
      case 3:
        return {
          cbc_score: Number($('s3-cbc-score').value),
          cbc_status: $('s3-cbc-status').value,
          aml_status: $('s3-aml').value,
          blacklist_status: $('s3-blacklist').value,
          decision: $('s3-decision').value,
          notes: $('s3-notes').value
        };
      case 4:
        return {
          gross_monthly_income: Number($('s4-income').value),
          monthly_expenses: Number($('s4-expenses').value),
          existing_monthly_debt: Number($('s4-debt').value),
          strategy_id: $('s4-strategy').value
        };
      case 5:
        return {
          decision: $('s5-decision').value,
          comments: $('s5-comments').value
        };
      case 6:
        return {
          approved_rate: Number($('s6-rate').value),
          origination_fee_pct: Number($('s6-fee').value),
          repayment_type: $('s6-repay-type').value,
          contract_ref: $('s6-contract-ref').value,
          signed_date: $('s6-signed-date').value,
          borrower_accepted: $('s6-accepted').checked
        };
      case 7:
        return {
          asset_type: $('s7-asset-type').value,
          valuation_amount: Number($('s7-valuation').value),
          title_ref: $('s7-title-ref').value,
          lien_status: $('s7-lien').value
        };
      case 8:
        return {
          flexcube_account_no: $('s8-fc-acc').value,
          gl_product_code: $('s8-gl-code').value,
          booking_branch: $('s8-branch').value,
          value_date: $('s8-value-date').value
        };
      case 9:
        return {
          disbursement_channel: $('s9-channel').value,
          transfer_ref: $('s9-ref').value,
          disbursement_date: $('s9-date').value,
          repayment_type: $('s9-repay-type').value
        };
      case 10:
        return { action: 'complete_step', billing_cycle: 'Monthly EOD Batch' };
      case 11:
        return {
          days_past_due: Number($('s11-dpd').value),
          classification: $('s11-class').value,
          notes: $('s11-notes').value
        };
      case 12:
        return {
          resolution: $('s12-resolution').value,
          lien_release_ref: $('s12-ref').value,
          recovery_amount: Number($('s12-recovery').value || 0),
          notes: $('s12-notes').value
        };
      default:
        return {};
    }
  }

  async function runStep10Action(action) {
    if (!appState.selectedLoanId) return;
    showAlert('');
    try {
      const updated = await MfiApi.submitStep(appState.selectedLoanId, 10, {
        action,
        installment_no: Number($('s10-inst-no').value),
        amount: Number($('s10-amount').value),
        channel: $('s10-channel').value
      });
      await refreshLoans(updated.loan_id);
      appState.activeStep = 10;
      renderActiveStep();
      showAlert(`Repayment action '${action}' completed.`, 'success');
    } catch (err) {
      showAlert(err.message || 'Repayment action failed.', 'error');
    }
  }

  async function openAuditDrawer() {
    $('audit-drawer').hidden = false;
    await loadAuditTable();
  }

  function closeAuditDrawer() {
    $('audit-drawer').hidden = true;
  }

  async function loadAuditTable() {
    try {
      const [verifyRes, bundle] = await Promise.all([
        MfiApi.verifyAudit(),
        MfiApi.exportAuditJson()
      ]);
      $('audit-summary').textContent = verifyRes.valid
        ? `Chain valid (${verifyRes.total_rows} records · head ${String(verifyRes.head_hash || '').slice(0, 16)}...)`
        : `Chain broken at seq ${verifyRes.broken_at_audit_id}: ${verifyRes.reason}`;

      const rows = (bundle.records || []).slice(-30).reverse();
      $('audit-tbody').innerHTML = rows.map((r) => `
        <tr>
          <td class="num">${r.audit_id}</td>
          <td>${escapeHtml(r.actor_role)} (${escapeHtml(r.actor_id)})</td>
          <td><strong>${escapeHtml(r.event_type)}</strong></td>
          <td>${escapeHtml(r.entity_id || r.entity_type || '')}</td>
          <td class="mono-hash">${escapeHtml((r.event_hash || '').slice(0, 16))}...</td>
        </tr>
      `).join('');
    } catch (err) {
      $('audit-summary').textContent = err.message || 'Failed to load audit chain.';
    }
  }

  function bindEvents() {
    document.querySelectorAll('.role-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        showAlert('');
        setRole(btn.getAttribute('data-role'));
      });
    });

    $('loan-selector').addEventListener('change', async (e) => {
      showAlert('');
      const id = e.target.value;
      if (!id) {
        await refreshLoans(null, { startNew: true });
      } else {
        await refreshLoans(id);
      }
    });

    $('btn-new-loan').addEventListener('click', async () => {
      setRole('Maker');
      await refreshLoans(null, { startNew: true });
      showAlert('Started a new loan application at Step 1 (Origination).', 'success');
    });

    $('btn-back').addEventListener('click', () => {
      if (appState.activeStep > 1) {
        showAlert('');
        appState.activeStep -= 1;
        renderActiveStep();
      }
    });

    $('s4-income').addEventListener('input', updateStep4Preview);
    $('s4-expenses').addEventListener('input', updateStep4Preview);
    $('s4-debt').addEventListener('input', updateStep4Preview);
    $('s11-dpd').addEventListener('input', updateStep11Preview);

    $('s10-capture-btn').addEventListener('click', () => runStep10Action('capture'));
    $('s10-pay-full-btn').addEventListener('click', () => runStep10Action('pay_full'));
    $('s10-overdue-btn').addEventListener('click', () => runStep10Action('simulate_overdue'));

    $('btn-theme').addEventListener('click', () => {
      const isDark = document.documentElement.dataset.theme === 'dark';
      const nextTheme = isDark ? 'light' : 'dark';
      document.documentElement.dataset.theme = nextTheme;
      localStorage.setItem('mfi_theme', nextTheme);
      $('btn-theme').textContent = `Theme: ${nextTheme === 'dark' ? 'Dark' : 'Light'}`;
    });

    $('btn-audit').addEventListener('click', openAuditDrawer);
    $('btn-close-audit').addEventListener('click', closeAuditDrawer);
    $('audit-drawer').addEventListener('click', (e) => {
      if (e.target === $('audit-drawer')) closeAuditDrawer();
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !$('audit-drawer').hidden) {
        closeAuditDrawer();
      }
    });

    $('audit-verify-btn').addEventListener('click', async () => {
      const res = await MfiApi.verifyAudit();
      $('audit-summary').textContent = res.valid
        ? `Chain valid (${res.total_rows} rows · head ${res.head_hash.slice(0, 16)}...)`
        : `Chain broken at seq ${res.broken_at_audit_id}: ${res.reason}`;
    });
    $('audit-tamper-btn').addEventListener('click', async () => {
      await MfiApi.simulateTamper();
      await loadAuditTable();
    });
    $('audit-reset-btn').addEventListener('click', async () => {
      await MfiApi.resetDemo();
      await refreshLoans(null, { startNew: true });
      await loadAuditTable();
    });
  }

  document.addEventListener('DOMContentLoaded', async () => {
    const savedTheme = localStorage.getItem('mfi_theme');
    if (savedTheme === 'dark' || savedTheme === 'light') {
      document.documentElement.dataset.theme = savedTheme;
      $('btn-theme').textContent = `Theme: ${savedTheme === 'dark' ? 'Dark' : 'Light'}`;
    }
    bindEvents();
    setRole('Maker');
    await refreshLoans(null, { startNew: true });
  });
})();
