/* ==========================================================================
   MFI 12-Step Loan Lifecycle API Client (Maker / Checker)
   ========================================================================== */
(function (global) {
  'use strict';

  const ROLE_USERS = {
    Maker: 'USR-MAKER-01',
    Checker: 'USR-CHECKER-02'
  };

  const state = {
    role: 'Maker',
    userId: ROLE_USERS.Maker,
    apiBase: '/api/v1/mfi'
  };

  function setActiveRole(role) {
    const normalized = role === 'Checker' ? 'Checker' : 'Maker';
    state.role = normalized;
    state.userId = ROLE_USERS[normalized];
    return { role: state.role, userId: state.userId };
  }

  function getActiveActor() {
    return { role: state.role, userId: state.userId };
  }

  async function request(path, options = {}) {
    const headers = Object.assign(
      {
        'Content-Type': 'application/json',
        'X-User-Role': state.role,
        'X-User-Id': state.userId
      },
      options.headers || {}
    );
    const res = await fetch(`${state.apiBase}${path}`, {
      method: options.method || 'GET',
      headers,
      body: options.body ? JSON.stringify(options.body) : undefined
    });
    const text = await res.text();
    let data = null;
    try {
      data = text ? JSON.parse(text) : null;
    } catch (_err) {
      data = { detail: text };
    }
    if (!res.ok) {
      const msg = (data && data.detail) || `HTTP ${res.status}`;
      const err = new Error(msg);
      err.status = res.status;
      err.payload = data;
      throw err;
    }
    return data;
  }

  const STEP_SLUGS = {
    2: '2-kyc',
    3: '3-bureau-aml',
    4: '4-appraisal',
    5: '5-approval',
    6: '6-offer-agreement',
    7: '7-collateral',
    8: '8-account-booking',
    9: '9-disbursement',
    10: '10-repayment',
    11: '11-monitoring-npl',
    12: '12-close-recover'
  };

  global.MfiApi = {
    setActiveRole,
    getActiveActor,
    listLifecycleLoans: () => request('/lifecycle/loans'),
    getLifecycleLoan: (loanId) => request(`/lifecycle/loans/${encodeURIComponent(loanId)}`),
    submitStep1: (payload) => request('/lifecycle/step/1-origination', { method: 'POST', body: payload }),
    submitStep: (loanId, stepNum, payload) => {
      const slug = STEP_SLUGS[stepNum];
      if (!slug) throw new Error(`Invalid step number: ${stepNum}`);
      return request(`/lifecycle/loans/${encodeURIComponent(loanId)}/step/${slug}`, {
        method: 'POST',
        body: payload
      });
    },
    verifyAudit: () => request('/audit/verify'),
    exportAuditJson: () => request('/audit/export?format=json'),
    simulateTamper: () => request('/audit/simulate-tamper', { method: 'POST' }),
    resetDemo: () => request('/demo/reset', { method: 'POST' })
  };
})(window);
