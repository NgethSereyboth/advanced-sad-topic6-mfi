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

def test_cif_casa_account_linking_and_gl(client,auth):
    ch_res=client.post('/api/v1/ccm/auth/login',json={'username':'uw.dara','password':'ccm2026'})
    assert ch_res.status_code==200
    checker_auth={'Authorization':'Bearer '+ch_res.json()['token']}

    # 1. Maker creates Borrower CIF (starts Unauthorized)
    br=client.post('/api/v1/ccm/borrowers',headers=auth,json={'full_name':'Sokha Vicheka','customer_type':'Individual','monthly_income_usd':1200,'monthly_expense_usd':300}).json()
    assert br['cif_no'] and br['auth_status']=='Unauthorized'

    # SoD: Maker cannot authorize own CIF
    assert client.post(f"/api/v1/ccm/borrowers/{br['borrower_id']}/authorize",headers=auth,json={}).status_code==403
    assert client.post(f"/api/v1/ccm/borrowers/{br['borrower_id']}/authorize",headers=checker_auth,json={}).status_code==200

    # 2. Maker opens Customer Bank Account (STDCUSAC, starts Unauthorized)
    acc=client.post('/api/v1/ccm/accounts',headers=auth,json={'borrower_id':br['borrower_id'],'currency':'USD','account_class':'SAV_KH','opening_balance_usd':100}).json()
    assert acc['account_no'] and acc['auth_status']=='Unauthorized'
    assert client.get(f"/api/v1/ccm/accounts/{acc['account_no']}/verify?borrower_id={br['borrower_id']}",headers=auth).json()['verified'] is False

    # 3. Originate loan and advance to Step 8
    base='/api/v1/ccm/lifecycle'
    loan=client.post(base+'/steps/1-origination',headers=auth,json={'borrower_id':br['borrower_id'],'amount_usd':800,'term_months':6,'interest_rate_pct':18}).json()['loan_id']
    for n,slug,hdr in [(2,'kyc',auth),(3,'bureau-aml',checker_auth),(4,'appraisal',auth),(5,'approval',checker_auth),(6,'offer-agreement',auth),(7,'collateral',auth)]:
        assert client.post(f'{base}/loans/{loan}/steps/{n}-{slug}',headers=hdr,json={'proposed_emi':150,'valuation_usd':1500,'perfected':True}).status_code==200

    # Step 8 must reject Unauthorized bank account
    assert client.post(f'{base}/loans/{loan}/steps/8-booking',headers=checker_auth,json={'settlement_account_no':acc['account_no']}).status_code==422

    # Checker authorizes bank account -> Verify succeeds -> Step 8 links account
    assert client.post(f"/api/v1/ccm/accounts/{acc['account_id']}/authorize",headers=checker_auth,json={}).status_code==200
    assert client.get(f"/api/v1/ccm/accounts/{acc['account_no']}/verify?borrower_id={br['borrower_id']}",headers=auth).json()['verified'] is True
    assert client.post(f'{base}/loans/{loan}/steps/8-booking',headers=checker_auth,json={'settlement_account_no':acc['account_no']}).status_code==200

    # Step 9: CP check + disbursement credits CASA balance + creates DSBR GL entry
    assert client.post(f'{base}/loans/{loan}/steps/9-disbursement',headers=checker_auth,json={'cp_kyc_ok':False}).status_code==422
    assert client.post(f'{base}/loans/{loan}/steps/9-disbursement',headers=checker_auth,json={'cp_kyc_ok':True,'cp_offer_signed':True,'cp_collateral_perfected':True,'cp_account_verified':True}).status_code==200
    accs_after_dsbr=[a for a in client.get(f"/api/v1/ccm/accounts?borrower_id={br['borrower_id']}",headers=auth).json() if a['account_id']==acc['account_id']]
    assert accs_after_dsbr[0]['balance_usd']==900.0

    # Step 10: CASA auto-debit deducts balance + creates REPY GL entry
    assert client.post(f'{base}/loans/{loan}/steps/10-repayment',headers=auth,json={'installment_no':1,'amount_usd':150,'channel':'casa_auto_debit'}).status_code==200
    accs_after_repy=[a for a in client.get(f"/api/v1/ccm/accounts?borrower_id={br['borrower_id']}",headers=auth).json() if a['account_id']==acc['account_id']]
    assert accs_after_repy[0]['balance_usd']==750.0

    # Step 11: DPD 95 -> NBC Substandard (20% provision, interest_in_suspense=1) + PROV GL entry
    s11=client.post(f'{base}/loans/{loan}/steps/11-monitoring',headers=checker_auth,json={'dpd_days':95})
    assert s11.status_code==200 and s11.json()['nbc']['classification']=='Substandard' and s11.json()['nbc']['provision_rate_pct']==20.0
    gl_codes=[g['event_code'] for g in client.get(f'/api/v1/ccm/gl/entries?loan_id={loan}',headers=auth).json()]
    assert {'DSBR','REPY','PROV'}.issubset(set(gl_codes))

def test_nbc_18pct_cap_and_decline_path(client,auth):
    ch_res=client.post('/api/v1/ccm/auth/login',json={'username':'uw.dara','password':'ccm2026'})
    checker_auth={'Authorization':'Bearer '+ch_res.json()['token']}
    b=client.post('/api/v1/ccm/borrowers',headers=auth,json={'full_name':'Cap Test','monthly_income_usd':1000,'monthly_expense_usd':200}).json()
    base='/api/v1/ccm/lifecycle'
    assert client.post(base+'/steps/1-origination',headers=auth,json={'borrower_id':b['borrower_id'],'amount_usd':500,'term_months':6,'interest_rate_pct':24}).status_code==422
    loan=client.post(base+'/steps/1-origination',headers=auth,json={'borrower_id':b['borrower_id'],'amount_usd':500,'term_months':6,'interest_rate_pct':18}).json()['loan_id']
    for n,slug,hdr in [(2,'kyc',auth),(3,'bureau-aml',checker_auth),(4,'appraisal',auth)]:
        assert client.post(f'{base}/loans/{loan}/steps/{n}-{slug}',headers=hdr,json={'proposed_emi':95}).status_code==200
    dec=client.post(f'{base}/loans/{loan}/steps/5-approval',headers=checker_auth,json={'decision':'decline','decline_reason':'High debt burden'})
    assert dec.status_code==200 and dec.json()['status']=='declined'
    assert client.post(f'{base}/loans/{loan}/steps/6-offer-agreement',headers=auth,json={}).status_code==409
