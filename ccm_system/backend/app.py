from contextlib import asynccontextmanager
from pathlib import Path
import json, secrets
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from .db import get_conn, init_db, new_id, utc_now
from .security import hash_password, verify_password, create_session, resolve_actor, require_roles, enforce_lifecycle_owner
from .strategies import evaluate_credit, STRATEGIES
from .amortization import generate_schedule
from .audit import append_audit, verify_hash_chain
from .seed import seed_database

@asynccontextmanager
async def lifespan(app):
    try: seed_database(reset=False)
    except Exception: init_db(reset=False)
    yield

app=FastAPI(title="CCM MFI-DLMS", version="2.1.0", lifespan=lifespan)

@app.middleware('http')
async def _no_cache_static_assets(request: Request, call_next):
    response=await call_next(request)
    p=request.url.path
    if p=='/' or p.endswith(('.html','.js','.css')): response.headers['Cache-Control']='no-store'
    return response

def actor(request):
    with get_conn() as c: return resolve_actor(c, request.headers.get('Authorization'), request.headers.get('X-User-Id'), request.headers.get('X-Role'))
def rows(sql,args=()):
    with get_conn() as c: return [dict(x) for x in c.execute(sql,args).fetchall()]
def one(sql,args=()):
    with get_conn() as c:
        x=c.execute(sql,args).fetchone(); return dict(x) if x else None
def audit(c, event, typ, ident, a, payload): append_audit(c,event,typ,ident,a,payload)
def need(a, roles): require_roles(a,set(roles))

def classify_nbc(dpd_days: int, outstanding_usd: float) -> tuple[str, float, bool, float]:
    d = max(0, int(dpd_days or 0))
    if d >= 360: cls, pct, susp = 'Loss', 100.0, True
    elif d >= 180: cls, pct, susp = 'Doubtful', 50.0, True
    elif d >= 90: cls, pct, susp = 'Substandard', 20.0, True
    elif d >= 30: cls, pct, susp = 'Special Mention', 3.0, False
    else: cls, pct, susp = 'Normal', 1.0, False
    return cls, pct, susp, round(float(outstanding_usd or 0) * pct / 100.0, 2)

def post_gl(c, event_code: str, loan_id: str|None, account_no: str|None, dr_code: str, dr_name: str, cr_code: str, cr_name: str, amount_usd: float, currency: str, narration: str, actor_id: str):
    c.execute(
        'INSERT INTO tbl_gl_entries(event_code,loan_id,account_no,dr_gl_code,dr_gl_name,cr_gl_code,cr_gl_name,amount_usd,currency,narration,actor_id,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
        (event_code, loan_id, account_no, dr_code, dr_name, cr_code, cr_name, round(float(amount_usd), 2), currency or 'USD', narration, actor_id, utc_now())
    )

def next_cif_no(c) -> str:
    n = c.execute('SELECT COUNT(*) FROM tbl_borrowers').fetchone()[0] + 1
    while True:
        cand = f'1070{n:04d}'
        if not c.execute('SELECT 1 FROM tbl_borrowers WHERE cif_no=?', (cand,)).fetchone():
            return cand
        n += 1

def verify_account_row(c, account_no: str, borrower_id: str|None=None, currency: str|None=None) -> dict:
    acc = c.execute('SELECT * FROM tbl_customer_accounts WHERE account_no=?', (account_no,)).fetchone()
    if not acc:
        return {'verified': False, 'reason': 'Account not found', 'checks': {'exists': False}, 'account': None}
    acc_d = dict(acc)
    br = c.execute('SELECT cif_no, auth_status FROM tbl_borrowers WHERE borrower_id=?', (acc_d['borrower_id'],)).fetchone()
    checks = {
        'exists': True,
        'owner_match': True if not borrower_id else (acc_d['borrower_id'] == borrower_id),
        'account_authorized': acc_d['auth_status'] == 'Authorized',
        'account_active': acc_d['account_status'] == 'Active',
        'cif_authorized': bool(br and br['auth_status'] == 'Authorized'),
        'currency_match': True if not currency else (acc_d['currency'] == currency),
    }
    ok = all(checks.values())
    reason = 'Verified' if ok else ', '.join(k for k, v in checks.items() if not v)
    return {'verified': ok, 'reason': reason, 'checks': checks, 'account': acc_d}

@app.get('/api/v1/ccm/health')
def health(): return {'status':'ok','service':'CCM MFI-DLMS'}

@app.post('/api/v1/ccm/auth/login')
def login(b:dict):
    with get_conn() as c:
        u=c.execute('select * from tbl_users where username=?',(b.get('username'),)).fetchone()
        if not u or not verify_password(b.get('password',''),u['password_hash']): raise HTTPException(401,'Invalid credentials')
        s=create_session(c,u); return {'token':s['token'],'user':{k:u[k] for k in ('user_id','username','full_name','role','lifecycle_role','branch_id')}}

@app.get('/api/v1/ccm/auth/me')
def me(request:Request): return actor(request)

@app.post('/api/v1/ccm/auth/logout')
def logout(request:Request):
    a=actor(request)
    with get_conn() as c: c.execute('delete from tbl_sessions where user_id=?',(a['user_id'],))
    return {'ok':True}

@app.get('/api/v1/ccm/auth/demo-users')
def demo_users(): return rows('select user_id,username,full_name,role,lifecycle_role,branch_id from tbl_users')

@app.get('/api/v1/ccm/dashboard/stats')
def stats(request:Request):
    actor(request)
    tot = (one("select coalesce(sum(amount_usd),0) n from tbl_loans where status in ('active','disbursed')") or {}).get('n',0)
    par_amt = (one("select coalesce(sum(amount_usd),0) n from tbl_loans where status in ('active','disbursed') and dpd_days>30") or {}).get('n',0)
    par_pct = round((par_amt / tot * 100.0), 2) if tot > 0 else 0
    return {
        'total_portfolio_usd': tot,
        'active_loans': (one("select count(*) n from tbl_loans where status in ('active','disbursed')") or {}).get('n',0),
        'pending_approvals': (one("select count(*) n from tbl_loans where status in ('pending','in_progress')") or {}).get('n',0),
        'par_ratio_pct': par_pct,
        'borrowers_count': (one('select count(*) n from tbl_borrowers') or {}).get('n',0),
        'authorized_accounts_count': (one("select count(*) n from tbl_customer_accounts where auth_status='Authorized'") or {}).get('n',0),
        'gl_entries_count': (one('select count(*) n from tbl_gl_entries') or {}).get('n',0),
        'sync_pending_count': (one("select count(*) n from tbl_sync_events where status='pending'") or {}).get('n',0),
        'branch_breakdown': rows('select branch_id,count(*) loans,coalesce(sum(amount_usd),0) portfolio_usd from tbl_loans group by branch_id'),
        'recent_audit': rows('select * from tbl_audit_logs order by log_id desc limit 10')
    }

@app.get('/api/v1/ccm/branches')
def branches(request:Request): actor(request); return rows('select * from tbl_branches')

@app.get('/api/v1/ccm/users')
def users(request:Request): need(actor(request),['admin']); return rows('select user_id,username,full_name,role,lifecycle_role,branch_id,email,status,created_at from tbl_users')

@app.post('/api/v1/ccm/users')
def add_user(b:dict,request:Request):
    a=actor(request); need(a,['admin']); uid=new_id('USR')
    with get_conn() as c: c.execute('insert into tbl_users(user_id,username,full_name,role,lifecycle_role,branch_id,email,password_hash,status,created_at) values(?,?,?,?,?,?,?,?,?,?)',(uid,b['username'],b['full_name'],b.get('role','staff'),b.get('lifecycle_role','maker'),b.get('branch_id'),b.get('email',''),hash_password(b.get('password','ccm2026')),'active',utc_now()))
    return {'user_id':uid}

@app.patch('/api/v1/ccm/users/{user_id}')
def edit_user(user_id:str,b:dict,request:Request):
    need(actor(request),['admin']); allowed={'role','lifecycle_role','status','full_name','branch_id'}
    with get_conn() as c:
        for k,v in b.items():
            if k in allowed: c.execute(f'update tbl_users set {k}=? where user_id=?',(v,user_id))
    return {'ok':True}

# --- FLEXCUBE STDCIF: Borrowers & Customer CIF ---
@app.get('/api/v1/ccm/borrowers')
def borrowers(request:Request): actor(request); return rows('select * from tbl_borrowers order by created_at desc')

@app.post('/api/v1/ccm/borrowers')
def add_borrower(b:dict,request:Request):
    a=actor(request); bid=new_id('BOR'); cid=new_id('CLI'); nid=b.get('national_id') or new_id('NID')
    with get_conn() as c:
        cif = b.get('cif_no') or next_cif_no(c)
        c.execute(
            'insert into tbl_borrowers(borrower_id,client_record_id,cif_no,customer_type,customer_category,full_name,short_name,national_id,nationality,id_expiry_date,phone,gender,branch_id,village,district,province,monthly_income_usd,monthly_expense_usd,existing_debt_usd,kyc_status,kyc_reference,aml_status,record_status,auth_status,maker_id,created_by,created_at) values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
            (bid,cid,cif,b.get('customer_type','Individual'),b.get('customer_category','INDIV'),b['full_name'],b.get('short_name') or b['full_name'].upper()[:24],nid,b.get('nationality','KH'),b.get('id_expiry_date','2030-12-31'),b.get('phone',''),b.get('gender',''),b.get('branch_id',a.get('branch_id')),b.get('village',''),b.get('district',''),b.get('province',''),b.get('monthly_income_usd',0),b.get('monthly_expense_usd',0),b.get('existing_debt_usd',0),b.get('kyc_status','pending'),b.get('kyc_reference',f'KYC-{cif}'),b.get('aml_status','clear'),'Open','Unauthorized',a['user_id'],a['user_id'],utc_now())
        )
        audit(c,'cif.created','borrower',bid,a,{'cif_no':cif,'full_name':b['full_name']})
        return {'borrower_id':bid,'client_record_id':cid,'cif_no':cif,'auth_status':'Unauthorized'}

@app.post('/api/v1/ccm/borrowers/{borrower_id}/authorize')
def authorize_borrower(borrower_id:str,request:Request):
    a=actor(request)
    with get_conn() as c:
        br = c.execute('select * from tbl_borrowers where borrower_id=?',(borrower_id,)).fetchone()
        if not br: raise HTTPException(404,'Borrower not found')
        enforce_lifecycle_owner(a,'checker',br['maker_id'])
        c.execute("update tbl_borrowers set auth_status='Authorized',kyc_status='verified',checker_id=?,authorized_at=? where borrower_id=?",(a['user_id'],utc_now(),borrower_id))
        audit(c,'cif.authorized','borrower',borrower_id,a,{'cif_no':br['cif_no']})
    return {'borrower_id':borrower_id,'cif_no':br['cif_no'],'auth_status':'Authorized'}

@app.patch('/api/v1/ccm/borrowers/{borrower_id}/kyc')
def kyc(borrower_id:str,b:dict,request:Request):
    a=actor(request)
    with get_conn() as c:
        c.execute('update tbl_borrowers set kyc_status=? where borrower_id=?',(b.get('kyc_status','verified'),borrower_id))
        audit(c,'cif.kyc_updated','borrower',borrower_id,a,b)
    return {'ok':True}

# --- FLEXCUBE STDCUSAC: Customer Bank Accounts (CASA) ---
@app.get('/api/v1/ccm/accounts')
def list_accounts(request:Request, borrower_id:str|None=None):
    actor(request)
    sql = 'SELECT a.*, b.full_name AS customer_name FROM tbl_customer_accounts a LEFT JOIN tbl_borrowers b ON a.borrower_id=b.borrower_id'
    if borrower_id: return rows(sql + ' WHERE a.borrower_id=? ORDER BY a.created_at DESC', (borrower_id,))
    return rows(sql + ' ORDER BY a.created_at DESC')

@app.post('/api/v1/ccm/accounts')
def open_account(b:dict,request:Request):
    a=actor(request); enforce_lifecycle_owner(a,'maker')
    bid=b['borrower_id']
    with get_conn() as c:
        br=c.execute('select * from tbl_borrowers where borrower_id=?',(bid,)).fetchone()
        if not br: raise HTTPException(404,'Borrower not found')
        cif=br['cif_no'] or next_cif_no(c)
        if not br['cif_no']: c.execute('update tbl_borrowers set cif_no=? where borrower_id=?',(cif,bid))
        seq=c.execute('select count(*) from tbl_customer_accounts where borrower_id=?',(bid,)).fetchone()[0]+1
        br_code=(br['branch_id'] or '001').replace('BR-','')
        acc_no=b.get('account_no') or f'001-{br_code[:3]}-{cif}-{seq:03d}'
        aid=new_id('ACC'); bal=float(b.get('opening_balance_usd', b.get('balance_usd', 0)) or 0)
        c.execute(
            'insert into tbl_customer_accounts(account_id,account_no,borrower_id,cif_no,branch_id,currency,account_class,balance_usd,nominee_name,nominee_relationship,standing_instruction,account_status,record_status,auth_status,maker_id,created_at) values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
            (aid,acc_no,bid,cif,b.get('branch_id',br['branch_id']),b.get('currency','USD'),b.get('account_class','SAV_KH'),bal,b.get('nominee_name',''),b.get('nominee_relationship',''),int(bool(b.get('standing_instruction',True))),'Active','Open','Unauthorized',a['user_id'],utc_now())
        )
        audit(c,'account.created','account',aid,a,{'account_no':acc_no,'cif_no':cif,'currency':b.get('currency','USD')})
        return {'account_id':aid,'account_no':acc_no,'cif_no':cif,'auth_status':'Unauthorized'}

@app.post('/api/v1/ccm/accounts/{account_id}/authorize')
def authorize_account(account_id:str,request:Request):
    a=actor(request)
    with get_conn() as c:
        acc=c.execute('select * from tbl_customer_accounts where account_id=?',(account_id,)).fetchone()
        if not acc: raise HTTPException(404,'Account not found')
        enforce_lifecycle_owner(a,'checker',acc['maker_id'])
        c.execute("update tbl_customer_accounts set auth_status='Authorized',account_status='Active',checker_id=?,authorized_at=? where account_id=?",(a['user_id'],utc_now(),account_id))
        audit(c,'account.authorized','account',account_id,a,{'account_no':acc['account_no']})
    return {'account_id':account_id,'account_no':acc['account_no'],'auth_status':'Authorized'}

@app.post('/api/v1/ccm/accounts/{account_id}/deposit')
def deposit_account(account_id:str,b:dict,request:Request):
    a=actor(request); amt=float(b.get('amount_usd',0) or 0)
    if amt <= 0: raise HTTPException(422,'Deposit amount must be positive')
    with get_conn() as c:
        acc=c.execute('select * from tbl_customer_accounts where account_id=?',(account_id,)).fetchone()
        if not acc: raise HTTPException(404,'Account not found')
        if acc['auth_status'] != 'Authorized' or acc['account_status'] != 'Active': raise HTTPException(422,'Account must be Authorized and Active')
        c.execute('update tbl_customer_accounts set balance_usd=balance_usd+? where account_id=?',(amt,account_id))
        post_gl(c,'DEPO',None,acc['account_no'],'100100','CASH_VAULT','210100','CUST_CASA_SETTLEMENT',amt,acc['currency'],f'Cash deposit to {acc["account_no"]}',a['user_id'])
        audit(c,'account.deposit','account',account_id,a,{'account_no':acc['account_no'],'amount_usd':amt})
        new_bal=c.execute('select balance_usd from tbl_customer_accounts where account_id=?',(account_id,)).fetchone()[0]
    return {'account_id':account_id,'account_no':acc['account_no'],'balance_usd':new_bal}

@app.get('/api/v1/ccm/accounts/{account_no}/verify')
def verify_account(account_no:str,request:Request,borrower_id:str|None=None,currency:str|None=None):
    actor(request)
    with get_conn() as c:
        return verify_account_row(c, account_no, borrower_id, currency)

# --- General Ledger Journal ---
@app.get('/api/v1/ccm/gl/entries')
def gl_entries(request:Request, loan_id:str|None=None):
    actor(request)
    if loan_id: return rows('select * from tbl_gl_entries where loan_id=? order by gl_id desc', (loan_id,))
    return rows('select * from tbl_gl_entries order by gl_id desc limit 100')

@app.get('/api/v1/ccm/groups')
def groups(request:Request): actor(request); return rows('select * from tbl_solidarity_groups')

@app.post('/api/v1/ccm/groups')
def add_group(b:dict,request:Request):
    actor(request); gid=new_id('GRP')
    with get_conn() as c: c.execute('insert into tbl_solidarity_groups(group_id,group_name,branch_id,leader_borrower_id,member_count,status,created_at) values(?,?,?,?,?,?,?)',(gid,b['group_name'],b.get('branch_id'),b.get('leader_borrower_id'),len(b.get('members',[])),'active',utc_now()))
    return {'group_id':gid}

@app.get('/api/v1/ccm/lifecycle/loans')
def loans(request:Request): actor(request); return rows('select * from tbl_loans order by created_at desc')

@app.get('/api/v1/ccm/lifecycle/loans/{loan_id}')
def loan_detail(loan_id:str,request:Request):
    actor(request); l=one('select * from tbl_loans where loan_id=?',(loan_id,))
    if not l: raise HTTPException(404,'Loan not found')
    return {
        'loan':l,
        'borrower':one('select * from tbl_borrowers where borrower_id=?',(l['borrower_id'],)),
        'accounts':rows('select * from tbl_customer_accounts where borrower_id=? order by created_at desc',(l['borrower_id'],)),
        'workflow':rows('select * from tbl_loan_workflow where loan_id=? order by step_no',(loan_id,)),
        'collaterals':rows('select * from tbl_collaterals where loan_id=?',(loan_id,)),
        'schedules':rows('select * from tbl_schedules where loan_id=?',(loan_id,)),
        'repayments':rows('select * from tbl_repayments where loan_id=?',(loan_id,)),
        'gl_entries':rows('select * from tbl_gl_entries where loan_id=? order by gl_id desc',(loan_id,))
    }

STEP_NAMES=['origination','kyc','bureau-aml','appraisal','approval','offer-agreement','collateral','booking','disbursement','repayment','monitoring','close-recover']
STEP_TITLES=['Origination & Application','KYC & Document Verification','CBC Bureau & AML Screening','Credit Appraisal & Scoring','Credit Decision & Approval','Offer & Loan Agreement','Collateral Perfection','FLEXCUBE Account Booking','CP Check & Disbursement','Repayment & EOD Allocation','DPD Aging & NBC Provisioning','Closure & Collateral Release']
OWNERS=['maker','maker','checker','maker','checker','maker','maker','checker','checker','maker','checker','checker']

def run_step(loan_id,n,b,a):
    with get_conn() as c:
        l=c.execute('select * from tbl_loans where loan_id=?',(loan_id,)).fetchone()
        if not l: raise HTTPException(404,'Loan not found')
        if l['status'] == 'declined' and n >= 6:
            raise HTTPException(409,'Loan was declined at Credit Approval')
        prev=c.execute('select status from tbl_loan_workflow where loan_id=? and step_no=?',(loan_id,n-1)).fetchone()
        if prev and prev['status']!='completed': raise HTTPException(409,'Prerequisite step incomplete')
        enforce_lifecycle_owner(a,OWNERS[n-1],l['maker_id'] if n==5 else None)
        payload=dict(b); upd={}

        if n==2:
            br=c.execute('select * from tbl_borrowers where borrower_id=?',(l['borrower_id'],)).fetchone()
            cif=br['cif_no'] or next_cif_no(c)
            c.execute("update tbl_borrowers set cif_no=?,kyc_status='verified' where borrower_id=?",(cif,l['borrower_id']))
            upd['cif_no']=cif; payload['cif_no']=cif

        if n==4:
            br=c.execute('select * from tbl_borrowers where borrower_id=?',(l['borrower_id'],)).fetchone()
            r=evaluate_credit(l['scoring_strategy'],br['monthly_income_usd'],br['monthly_expense_usd'],br['existing_debt_usd'],b.get('proposed_emi',0),0)
            payload['credit']=r
            upd={'dti_ratio':r.get('dti_ratio',0),'dscr_ratio':r.get('dscr_ratio',0),'risk_band':r.get('risk_band','medium')}

        if n==5:
            dec=str(b.get('decision','approve')).lower()
            if dec=='decline':
                reason=b.get('decline_reason') or b.get('notes') or 'Declined by Credit Committee'
                c.execute("update tbl_loan_workflow set status='declined',actor_id=?,actor_name=?,notes=?,payload_json=?,completed_at=? where loan_id=? and step_no=5",(a['user_id'],a.get('full_name',''),reason,json.dumps(payload),utc_now(),loan_id))
                c.execute("update tbl_loans set status='declined',decline_reason=?,checker_id=?,current_step=5,updated_at=? where loan_id=?",(reason,a['user_id'],utc_now(),loan_id))
                audit(c,'loan.declined','loan',loan_id,a,{'reason':reason})
                return {'loan_id':loan_id,'step':5,'status':'declined','reason':reason}
            upd['checker_id']=a['user_id']

        if n==6:
            if b.get('customer_accepted') is False:
                raise HTTPException(422,'Customer must accept and sign the loan offer')

        if n==7:
            cid=new_id('COL')
            c.execute('insert into tbl_collaterals(collateral_id,loan_id,collateral_type,valuation_usd,document_ref,perfected,verified_by,created_at) values(?,?,?,?,?,?,?,?)',(cid,loan_id,b.get('collateral_type','guarantee'),b.get('valuation_usd',0),b.get('document_ref',''),int(bool(b.get('perfected',True))),a['user_id'],utc_now()))

        if n==8:
            req_acc = b.get('settlement_account_no') or l['settlement_account_no']
            if req_acc:
                ver = verify_account_row(c, req_acc, l['borrower_id'], l['currency'])
                if not ver['verified']:
                    raise HTTPException(422, f"Settlement bank account verification failed: {ver['reason']}")
                upd['settlement_account_no'] = req_acc
            else:
                auth_acc = c.execute("select account_no from tbl_customer_accounts where borrower_id=? and auth_status='Authorized' and account_status='Active' order by created_at limit 1",(l['borrower_id'],)).fetchone()
                if b.get('require_verified_account') and not auth_acc:
                    raise HTTPException(422, 'No Authorized active customer bank account found for borrower')
                if auth_acc:
                    upd['settlement_account_no'] = auth_acc['account_no']
            upd['flexcube_account_no'] = 'FC-KH-' + secrets.token_hex(5).upper()
            payload['settlement_account_no'] = upd.get('settlement_account_no')

        if n==9:
            cp_flags = [b.get('cp_kyc_ok', True), b.get('cp_offer_signed', True), b.get('cp_collateral_perfected', True), b.get('cp_account_verified', True)]
            if not all(cp_flags):
                raise HTTPException(422, 'All Conditions Precedent (CP) must be verified before disbursement')
            upd['cp_verified'] = 1
            schedule=generate_schedule(l['amount_usd'],l['interest_rate_pct'],l['term_months'],l['repayment_method'])
            for i,s in enumerate(schedule,1):
                c.execute('insert into tbl_schedules(schedule_id,loan_id,installment_no,due_date,principal_usd,interest_usd,total_due_usd,paid_usd,status) values(?,?,?,?,?,?,?,?,?)',(new_id('SCH'),loan_id,i,s['due_date'],s['principal_usd'],s['interest_usd'],s['total_due_usd'],0,'due'))
            stl_acc = l['settlement_account_no']
            if stl_acc:
                c.execute('update tbl_customer_accounts set balance_usd=balance_usd+? where account_no=?',(l['amount_usd'],stl_acc))
                post_gl(c,'DSBR',loan_id,stl_acc,'120100','LOAN_PRINCIPAL_ASSET','210100','CUST_CASA_SETTLEMENT',l['amount_usd'],l['currency'],f'Loan disbursement {loan_id} credited to CASA {stl_acc}',a['user_id'])
            else:
                post_gl(c,'DSBR',loan_id,None,'120100','LOAN_PRINCIPAL_ASSET','100100','CASH_CLEARING',l['amount_usd'],l['currency'],f'Loan disbursement {loan_id} via branch clearing',a['user_id'])
            upd.update(status='active',disbursed_at=utc_now())

        if n==10:
            amount=float(b.get('amount_usd',0)); channel=b.get('channel','cash'); inst_no=int(b.get('installment_no',1))
            stl_acc=l['settlement_account_no']
            if channel=='casa_auto_debit':
                if not stl_acc: raise HTTPException(422,'No linked settlement bank account for CASA auto-debit')
                acc=c.execute('select balance_usd from tbl_customer_accounts where account_no=?',(stl_acc,)).fetchone()
                if not acc or acc['balance_usd'] < amount: raise HTTPException(422,'Insufficient balance in linked CASA account')
                c.execute('update tbl_customer_accounts set balance_usd=balance_usd-? where account_no=?',(amount,stl_acc))
            c.execute('insert into tbl_repayments(repayment_id,client_record_id,loan_id,installment_no,amount_usd,currency,channel,reference_no,collected_by,reconciled,recon_status,paid_at) values(?,?,?,?,?,?,?,?,?,?,?,?)',(new_id('RPA'),b.get('client_record_id') or new_id('RCR'),loan_id,inst_no,amount,'USD',channel,b.get('reference_no',''),a['user_id'],1 if channel=='casa_auto_debit' else 0,'reconciled' if channel=='casa_auto_debit' else 'pending',utc_now()))
            c.execute('update tbl_schedules set paid_usd=paid_usd+?,status=case when paid_usd+?>=total_due_usd then "paid" else status end where loan_id=? and installment_no=?',(amount,amount,loan_id,inst_no))
            dr_code, dr_name = ('210100','CUST_CASA_SETTLEMENT') if channel=='casa_auto_debit' else ('100100','CASH_CLEARING')
            post_gl(c,'REPY',loan_id,stl_acc,dr_code,dr_name,'120100','LOAN_PRINCIPAL_ASSET',amount,l['currency'],f'Repayment installment #{inst_no} via {channel}',a['user_id'])

        if n==11:
            dpd = int(b.get('dpd_days', l['dpd_days'] or 0))
            cls, pct, susp, prov_amt = classify_nbc(dpd, l['amount_usd'])
            upd.update(dpd_days=dpd, nbc_classification=cls, provision_rate_pct=pct, provision_amount_usd=prov_amt, interest_in_suspense=int(susp))
            payload['nbc'] = {'dpd_days':dpd,'classification':cls,'provision_rate_pct':pct,'provision_amount_usd':prov_amt,'interest_in_suspense':susp}
            if prov_amt > 0:
                post_gl(c,'PROV',loan_id,l['settlement_account_no'],'520100','PROVISION_EXPENSE','129900','ALLOWANCE_LOAN_LOSS',prov_amt,l['currency'],f'NBC {cls} ({pct}%) provision for {loan_id} at {dpd} DPD',a['user_id'])

        if n==12:
            final_st=b.get('status','closed')
            upd['status']=final_st
            if final_st=='closed':
                c.execute('update tbl_collaterals set released=1,released_at=? where loan_id=?',(utc_now(),loan_id))

        c.execute('update tbl_loan_workflow set status="completed",actor_id=?,actor_name=?,notes=?,payload_json=?,completed_at=? where loan_id=? and step_no=?',(a['user_id'],a.get('full_name',''),b.get('notes',''),json.dumps(payload),utc_now(),loan_id,n))
        c.execute('update tbl_loans set current_step=?,updated_at=? where loan_id=?',(n,utc_now(),loan_id))
        if upd: c.execute('update tbl_loans set '+','.join(k+'=?' for k in upd)+' where loan_id=?',(*upd.values(),loan_id))
        audit(c,'lifecycle_step','loan',loan_id,a,{'step':n,'payload':payload})
    return {'loan_id':loan_id,'step':n,'status':'completed', **({ 'nbc': payload['nbc'] } if n==11 else {})}

@app.post('/api/v1/ccm/lifecycle/steps/1-origination')
def originate(b:dict,request:Request):
    a=actor(request); enforce_lifecycle_owner(a,'maker'); bid=b['borrower_id']; lid=new_id('LOAN'); br=one('select * from tbl_borrowers where borrower_id=?',(bid,))
    if not br: raise HTTPException(404,'Borrower not found')
    rate = float(b.get('interest_rate_pct', 18))
    if rate > 18.0: raise HTTPException(422, 'Interest rate exceeds NBC 18% p.a. MFI ceiling')
    stl_acc = b.get('settlement_account_no') or None
    with get_conn() as c:
        c.execute('insert into tbl_loans(loan_id,client_record_id,borrower_id,cif_no,settlement_account_no,group_id,branch_id,product_type,currency,amount_usd,term_months,interest_rate_pct,repayment_method,scoring_strategy,status,current_step,maker_id,created_at,updated_at) values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(lid,b.get('client_record_id') or new_id('LCR'),bid,br.get('cif_no'),stl_acc,b.get('group_id'),b.get('branch_id',br['branch_id']),b.get('product_type','individual'),b.get('currency','USD'),b.get('amount_usd',1000),b.get('term_months',12),rate,b.get('repayment_method','declining'),b.get('scoring_strategy','StandardDTI'),'pending',1,a['user_id'],utc_now(),utc_now()))
        for i,name in enumerate(STEP_NAMES,1): c.execute('insert into tbl_loan_workflow(loan_id,step_no,step_key,step_name,track,owner_role,status,actor_id,actor_name,notes,payload_json,completed_at) values(?,?,?,?,?,?,?,?,?,?,?,?)',(lid,i,f'{i}-{name}',STEP_TITLES[i-1],'business_credit' if i<=7 else 'operations_core',OWNERS[i-1],'completed' if i==1 else 'pending',a['user_id'] if i==1 else None,a.get('full_name') if i==1 else None,'',json.dumps(b) if i==1 else '{}',utc_now() if i==1 else None))
        audit(c,'loan_origination','loan',lid,a,b)
    return {'loan_id':lid,'cif_no':br.get('cif_no')}

def _step_endpoint(n):
    def endpoint(loan_id:str,b:dict,request:Request): return run_step(loan_id,n,b,actor(request))
    endpoint.__name__='step_'+str(n); return endpoint
for _n in range(2,13): app.add_api_route('/api/v1/ccm/lifecycle/loans/{loan_id}/steps/'+str(_n)+'-'+STEP_NAMES[_n-1],_step_endpoint(_n),methods=['POST'])

@app.get('/api/v1/ccm/repayments')
def get_repayments(request:Request): actor(request); return rows('select * from tbl_repayments order by paid_at desc')

@app.post('/api/v1/ccm/repayments')
def add_repayment(b:dict,request:Request):
    a=actor(request); lid=b['loan_id']; l=one('select * from tbl_loans where loan_id=?',(lid,)); rid=new_id('RPA')
    if not l: raise HTTPException(404,'Loan not found')
    with get_conn() as c: c.execute('insert into tbl_repayments(repayment_id,client_record_id,loan_id,installment_no,amount_usd,currency,channel,reference_no,collected_by,reconciled,recon_status,paid_at) values(?,?,?,?,?,?,?,?,?,?,?,?)',(rid,b.get('client_record_id') or new_id('RCR'),lid,b.get('installment_no',1),b['amount_usd'],b.get('currency','USD'),b.get('channel','cash'),b.get('reference_no',''),a['user_id'],0,'pending',utc_now()))
    return {'repayment_id':rid}

@app.post('/api/v1/ccm/repayments/reconcile')
def reconcile(b:dict,request:Request):
    actor(request)
    with get_conn() as c:
        c.execute('update tbl_repayments set reconciled=1,recon_status="reconciled" where repayment_id=?',(b.get('repayment_id'),)); return {'ok':True}

@app.get('/api/v1/ccm/strategies')
def strategies(request:Request): actor(request); return {'strategies':STRATEGIES,'rules':rows('select * from tbl_credit_rules')}

@app.put('/api/v1/ccm/strategies/rules')
def rules(b:dict,request:Request):
    a=actor(request); need(a,['admin','committee'])
    with get_conn() as c:
        for k,v in b.items(): c.execute('insert or replace into tbl_credit_rules(rule_key,value_json,version,updated_by,updated_at) values(?,?,?,?,?)',(k,json.dumps(v),1,a['user_id'],utc_now()))
    return {'ok':True}

@app.get('/api/v1/ccm/reports/portfolio')
def report(request:Request): actor(request); return {'loans':rows('select * from tbl_loans'),'total_portfolio_usd':(one('select coalesce(sum(amount_usd),0) n from tbl_loans') or {}).get('n',0)}

@app.get('/api/v1/ccm/audit/logs')
def audit_logs(request:Request): actor(request); return rows('select * from tbl_audit_logs order by log_id')

@app.get('/api/v1/ccm/audit/verify')
def audit_verify(request:Request): actor(request); return verify_hash_chain(get_conn())

@app.post('/api/v1/ccm/audit/simulate-tamper')
def tamper(request:Request):
    need(actor(request),['admin'])
    with get_conn() as c: c.execute("update tbl_audit_logs set payload_json='{}' where log_id=(select log_id from tbl_audit_logs limit 1)")
    return {'ok':True}

@app.post('/api/v1/ccm/demo/reset')
def reset(request:Request): need(actor(request),['admin']); return seed_database(reset=True)

@app.get('/api/v1/ccm/sync/events')
def sync_get(request:Request): actor(request); return rows('select * from tbl_sync_events')

@app.post('/api/v1/ccm/sync/events')
def sync_post(b:dict,request:Request):
    a=actor(request); results=[]
    with get_conn() as c:
        for item in b.get('events',[]):
            key=item['idempotency_key']; old=c.execute('select event_id from tbl_sync_events where idempotency_key=?',(key,)).fetchone()
            if old: results.append({'idempotency_key':key,'status':'duplicate'}); continue
            eid=new_id('SYN'); c.execute('insert into tbl_sync_events(event_id,idempotency_key,entity_type,payload_json,status,actor_id,created_at,processed_at) values(?,?,?,?,?,?,?,?)',(eid,key,item.get('type',''),json.dumps(item.get('payload',{})),'synced',a['user_id'],utc_now(),utc_now())); results.append({'idempotency_key':key,'status':'synced'})
    return {'results':results}

_FRONTEND_DIR = Path(__file__).resolve().parents[1] / 'frontend'
if _FRONTEND_DIR.exists():
    app.mount('/', StaticFiles(directory=str(_FRONTEND_DIR), html=True), name='frontend')
