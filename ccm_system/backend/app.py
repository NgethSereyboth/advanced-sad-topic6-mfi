from contextlib import asynccontextmanager
from pathlib import Path
import json, secrets, sqlite3
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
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

app=FastAPI(title="CCM MFI-DLMS", version="2.0.0", lifespan=lifespan)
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
def bodydict(x): return x if isinstance(x,dict) else {}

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
    actor(request); return {'total_portfolio_usd':(one("select coalesce(sum(amount_usd),0) n from tbl_loans where status in ('active','disbursed')") or {}).get('n',0),'active_loans':(one("select count(*) n from tbl_loans where status in ('active','disbursed')") or {}).get('n',0),'pending_approvals':(one("select count(*) n from tbl_loans where status='pending'") or {}).get('n',0),'par_ratio_pct':0,'borrowers_count':(one('select count(*) n from tbl_borrowers') or {}).get('n',0),'sync_pending_count':(one("select count(*) n from tbl_sync_events where status='pending'") or {}).get('n',0),'branch_breakdown':rows('select branch_id,count(*) loans,coalesce(sum(amount_usd),0) portfolio_usd from tbl_loans group by branch_id'),'recent_audit':rows('select * from tbl_audit_logs order by created_at desc limit 10')}
@app.get('/api/v1/ccm/branches')
def branches(request:Request): actor(request); return rows('select * from tbl_branches')
@app.get('/api/v1/ccm/users')
def users(request:Request): need(actor(request),['admin']); return rows('select user_id,username,full_name,role,lifecycle_role,branch_id,email,status,created_at from tbl_users')
@app.post('/api/v1/ccm/users')
def add_user(b:dict,request:Request):
    a=actor(request); need(a,['admin']); uid=new_id('USR')
    with get_conn() as c: c.execute('insert into tbl_users(user_id,username,full_name,role,lifecycle_role,branch_id,email,password_hash,status,created_at) values(?,?,?,?,?,?,?,?,?,?)',(uid,b['username'],b['full_name'],b.get('role','staff'),b.get('lifecycle_role','Maker'),b.get('branch_id'),b.get('email',''),hash_password(b.get('password','ccm2026')),'active',utc_now()))
    return {'user_id':uid}
@app.patch('/api/v1/ccm/users/{user_id}')
def edit_user(user_id:str,b:dict,request:Request):
    need(actor(request),['admin']); allowed={'role','lifecycle_role','status','full_name','branch_id'}
    with get_conn() as c:
        for k,v in b.items():
            if k in allowed: c.execute(f'update tbl_users set {k}=? where user_id=?',(v,user_id))
    return {'ok':True}
@app.get('/api/v1/ccm/borrowers')
def borrowers(request:Request): actor(request); return rows('select * from tbl_borrowers')
@app.post('/api/v1/ccm/borrowers')
def add_borrower(b:dict,request:Request):
    a=actor(request); bid=new_id('BOR'); cid=new_id('CLI')
    with get_conn() as c:
        c.execute('insert into tbl_borrowers(borrower_id,client_record_id,full_name,national_id,phone,gender,branch_id,village,district,province,monthly_income_usd,monthly_expense_usd,existing_debt_usd,kyc_status,created_by,created_at) values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(bid,cid,b['full_name'],b.get('national_id',''),b.get('phone',''),b.get('gender',''),b.get('branch_id',a.get('branch_id')),b.get('village',''),b.get('district',''),b.get('province',''),b.get('monthly_income_usd',0),b.get('monthly_expense_usd',0),b.get('existing_debt_usd',0),b.get('kyc_status','pending'),a['user_id'],utc_now()))
        return {'borrower_id':bid,'client_record_id':cid}
@app.patch('/api/v1/ccm/borrowers/{borrower_id}/kyc')
def kyc(borrower_id:str,b:dict,request:Request):
    a=actor(request)
    with get_conn() as c: c.execute('update tbl_borrowers set kyc_status=? where borrower_id=?',(b.get('kyc_status','verified'),borrower_id))
    return {'ok':True}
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
    return {'loan':l,'borrower':one('select * from tbl_borrowers where borrower_id=?',(l['borrower_id'],)),'workflow':rows('select * from tbl_loan_workflow where loan_id=? order by step_no',(loan_id,)),'collaterals':rows('select * from tbl_collaterals where loan_id=?',(loan_id,)),'schedules':rows('select * from tbl_schedules where loan_id=?',(loan_id,)),'repayments':rows('select * from tbl_repayments where loan_id=?',(loan_id,))}
STEP_NAMES=['origination','kyc','bureau-aml','appraisal','approval','offer-agreement','collateral','booking','disbursement','repayment','monitoring','close-recover']
STEP_TITLES=['Origination & Application','KYC & Document Verification','CBC Bureau & AML Screening','Credit Appraisal & Scoring','Credit Decision & Approval','Offer & Loan Agreement','Collateral Perfection','FLEXCUBE Account Booking','Disbursement & Schedule','Repayment Collection','DPD Aging & NPL Monitoring','Closure & Collateral Release']
OWNERS=['maker','maker','checker','maker','checker','maker','maker','checker','checker','maker','checker','checker']
def run_step(loan_id,n,b,a):
    with get_conn() as c:
        l=c.execute('select * from tbl_loans where loan_id=?',(loan_id,)).fetchone()
        if not l: raise HTTPException(404,'Loan not found')
        prev=c.execute('select status from tbl_loan_workflow where loan_id=? and step_no=?',(loan_id,n-1)).fetchone()
        if prev and prev['status']!='completed': raise HTTPException(409,'Prerequisite step incomplete')
        enforce_lifecycle_owner(a,OWNERS[n-1],l['maker_id'] if n==5 else None)
        payload=dict(b); upd={}
        if n==4:
            br=c.execute('select * from tbl_borrowers where borrower_id=?',(l['borrower_id'],)).fetchone(); r=evaluate_credit(l['scoring_strategy'],br['monthly_income_usd'],br['monthly_expense_usd'],br['existing_debt_usd'],b.get('proposed_emi',0),0); payload['credit']=r; upd={'dti_ratio':r.get('dti_ratio',0),'dscr_ratio':r.get('dscr_ratio',0),'risk_band':r.get('risk_band','medium')}
        if n==7:
            cid=new_id('COL'); c.execute('insert into tbl_collaterals(collateral_id,loan_id,collateral_type,valuation_usd,document_ref,perfected,verified_by,created_at) values(?,?,?,?,?,?,?,?)',(cid,loan_id,b.get('collateral_type','guarantee'),b.get('valuation_usd',0),b.get('document_ref',''),int(bool(b.get('perfected'))),a['user_id'],utc_now()))
        if n==8: upd['flexcube_account_no']='FC-KH-'+secrets.token_hex(5).upper()
        if n==9:
            schedule=generate_schedule(l['amount_usd'],l['interest_rate_pct'],l['term_months'],l['repayment_method'])
            for i,s in enumerate(schedule,1): c.execute('insert into tbl_schedules(schedule_id,loan_id,installment_no,due_date,principal_usd,interest_usd,total_due_usd,paid_usd,status) values(?,?,?,?,?,?,?,?,?)',(new_id('SCH'),loan_id,i,s['due_date'],s['principal_usd'],s['interest_usd'],s['total_due_usd'],0,'due'))
            upd.update(status='active',disbursed_at=utc_now())
        if n==10:
            amount=float(b.get('amount_usd',0)); c.execute('insert into tbl_repayments(repayment_id,client_record_id,loan_id,installment_no,amount_usd,currency,channel,reference_no,collected_by,reconciled,recon_status,paid_at) values(?,?,?,?,?,?,?,?,?,?,?,?)',(new_id('RPA'),b.get('client_record_id') or new_id('RCR'),loan_id,b.get('installment_no',1),amount,'USD',b.get('channel','cash'),b.get('reference_no',''),a['user_id'],0,'pending',utc_now())); c.execute('update tbl_schedules set paid_usd=paid_usd+?,status=case when paid_usd+?>=total_due_usd then "paid" else status end where loan_id=? and installment_no=?',(amount,amount,loan_id,b.get('installment_no',1)))
        if n==12: upd['status']=b.get('status','closed')
        c.execute('update tbl_loan_workflow set status="completed",actor_id=?,actor_name=?,notes=?,payload_json=?,completed_at=? where loan_id=? and step_no=?',(a['user_id'],a.get('full_name',''),b.get('notes',''),json.dumps(payload),utc_now(),loan_id,n))
        c.execute('update tbl_loans set current_step=?,updated_at=? where loan_id=?',(n,utc_now(),loan_id))
        if upd: c.execute('update tbl_loans set '+','.join(k+'=?' for k in upd)+' where loan_id=?',(*upd.values(),loan_id))
        audit(c,'lifecycle_step','loan',loan_id,a,{'step':n,'payload':payload})
    return {'loan_id':loan_id,'step':n,'status':'completed'}
@app.post('/api/v1/ccm/lifecycle/steps/1-origination')
def originate(b:dict,request:Request):
    a=actor(request); enforce_lifecycle_owner(a,'maker'); bid=b['borrower_id']; lid=new_id('LOAN'); br=one('select * from tbl_borrowers where borrower_id=?',(bid,))
    if not br: raise HTTPException(404,'Borrower not found')
    with get_conn() as c:
        c.execute('insert into tbl_loans(loan_id,client_record_id,borrower_id,group_id,branch_id,product_type,currency,amount_usd,term_months,interest_rate_pct,repayment_method,scoring_strategy,status,current_step,maker_id,created_at,updated_at) values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(lid,b.get('client_record_id') or new_id('LCR'),bid,b.get('group_id'),b.get('branch_id',br['branch_id']),b.get('product_type','individual'),b.get('currency','USD'),b.get('amount_usd',1000),b.get('term_months',12),b.get('interest_rate_pct',18),b.get('repayment_method','declining'),b.get('scoring_strategy','StandardDTI'),'pending',1,a['user_id'],utc_now(),utc_now()))
        for i,name in enumerate(STEP_NAMES,1): c.execute('insert into tbl_loan_workflow(loan_id,step_no,step_key,step_name,track,owner_role,status,actor_id,actor_name,notes,payload_json,completed_at) values(?,?,?,?,?,?,?,?,?,?,?,?)',(lid,i,f'{i}-{name}',STEP_TITLES[i-1],'business_credit' if i<=7 else 'operations_core',OWNERS[i-1],'completed' if i==1 else 'pending',a['user_id'] if i==1 else None,a.get('full_name') if i==1 else None,'',json.dumps(b) if i==1 else '{}',utc_now() if i==1 else None))
        audit(c,'loan_origination','loan',lid,a,b)
    return {'loan_id':lid}

def _step_endpoint(n):
    def endpoint(loan_id:str,b:dict,request:Request): return run_step(loan_id,n,b,actor(request))
    endpoint.__name__='step_'+str(n); return endpoint
for _n in range(2,13): app.add_api_route('/api/v1/ccm/lifecycle/loans/{loan_id}/steps/'+str(_n)+'-'+STEP_NAMES[_n-1],_step_endpoint(_n),methods=['POST'])
@app.get('/api/v1/ccm/repayments')
def get_repayments(request:Request): actor(request); return rows('select * from tbl_repayments')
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
def audit_logs(request:Request): actor(request); return rows('select * from tbl_audit_logs order by created_at')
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
