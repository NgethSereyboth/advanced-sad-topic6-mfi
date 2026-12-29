def test_auth_and_role(client,auth):
    assert client.get('/api/v1/ccm/auth/me',headers=auth).status_code==200
    assert client.get('/api/v1/ccm/auth/demo-users').status_code==200
    assert client.get('/api/v1/ccm/users',headers=auth).status_code==403

def test_borrower_group_sync(client,auth):
    b=client.post('/api/v1/ccm/borrowers',headers=auth,json={'full_name':'Test Borrower'}).json()
    assert b['borrower_id']
    assert client.post('/api/v1/ccm/groups',headers=auth,json={'group_name':'Test'}).status_code==200
    event={'idempotency_key':'offline-1','type':'borrower_create','payload':{'full_name':'Offline'}}
    one=client.post('/api/v1/ccm/sync/events',headers=auth,json={'events':[event]}).json()
    two=client.post('/api/v1/ccm/sync/events',headers=auth,json={'events':[event]}).json()
    assert one['results'][0]['status']=='synced' and two['results'][0]['status']=='duplicate'

def test_full_lifecycle_and_audit(client,auth):
    ch_res=client.post('/api/v1/ccm/auth/login',json={'username':'uw.dara','password':'ccm2026'})
    assert ch_res.status_code==200
    checker_auth={'Authorization':'Bearer '+ch_res.json()['token']}
    b=client.post('/api/v1/ccm/borrowers',headers=auth,json={'full_name':'Borrower','monthly_income_usd':1000,'monthly_expense_usd':250}).json()
    base='/api/v1/ccm/lifecycle'
    assert client.post(base+'/loans/x/steps/2-kyc',headers=auth,json={}).status_code==404
    loan=client.post(base+'/steps/1-origination',headers=auth,json={'borrower_id':b['borrower_id'],'amount_usd':600,'term_months':6}).json()['loan_id']
    assert client.post(f'{base}/loans/{loan}/steps/3-bureau-aml',headers=auth,json={}).status_code==409
    maker_steps={2,4,6,7,10}
    for n,slug in [(2,'kyc'),(3,'bureau-aml'),(4,'appraisal'),(5,'approval'),(6,'offer-agreement'),(7,'collateral'),(8,'booking'),(9,'disbursement'),(10,'repayment'),(11,'monitoring'),(12,'close-recover')]:
        if n in (3,5):
            assert client.post(f'{base}/loans/{loan}/steps/{n}-{slug}',headers=auth,json={}).status_code==403
        hdr=auth if n in maker_steps else checker_auth
        r=client.post(f'{base}/loans/{loan}/steps/{n}-{slug}',headers=hdr,json={'amount_usd':20,'proposed_emi':110,'valuation_usd':1200,'perfected':True})
        assert r.status_code==200,(n,r.text)
    assert client.get('/api/v1/ccm/audit/verify',headers=auth).json()['valid'] is True
    adm_res=client.post('/api/v1/ccm/auth/login',json={'username':'admin.kosal','password':'ccm2026'})
    assert adm_res.status_code==200
    adm_auth={'Authorization':'Bearer '+adm_res.json()['token']}
    assert client.post('/api/v1/ccm/audit/simulate-tamper',headers=adm_auth,json={}).status_code==200
    assert client.get('/api/v1/ccm/audit/verify',headers=auth).json()['valid'] is False

def test_reports_strategies_reset(client,auth):
    assert client.get('/api/v1/ccm/reports/portfolio',headers=auth).status_code==200
    assert client.put('/api/v1/ccm/strategies/rules',headers=auth,json={'max_dti':0.4}).status_code==403
    assert client.get('/api/v1/ccm/dashboard/stats',headers=auth).status_code==200
