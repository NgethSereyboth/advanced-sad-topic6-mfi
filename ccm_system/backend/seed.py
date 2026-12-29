"""Deterministic demo data for the CCM platform."""
import json
from . import db
from .security import hash_password
from .audit import append_audit
from .amortization import generate_schedule

STEPS=[('1-origination','Origination & Application','business_credit','maker'),('2-kyc','KYC & Document Verification','business_credit','maker'),('3-bureau-aml','CBC Bureau & AML Screening','business_credit','checker'),('4-appraisal','Credit Appraisal & Scoring','business_credit','maker'),('5-approval','Credit Decision & Approval','business_credit','checker'),('6-offer-agreement','Offer & Loan Agreement','business_credit','maker'),('7-collateral','Collateral Perfection','business_credit','maker'),('8-booking','FLEXCUBE Account Booking','operations_core','checker'),('9-disbursement','Disbursement & Schedule','operations_core','checker'),('10-repayment','Repayment Collection','operations_core','maker'),('11-monitoring','DPD Aging & NPL Monitoring','operations_core','checker'),('12-close-recover','Closure & Collateral Release','operations_core','checker')]

def seed_database(reset: bool=False) -> dict:
    with db.get_conn() as c:
        existing_tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    if not reset and not {'tbl_customer_accounts', 'tbl_gl_entries'}.issubset(existing_tables):
        reset = True
    db.init_db(reset); now=db.utc_now()
    with db.get_conn() as c:
        if not reset and c.execute('SELECT COUNT(*) FROM tbl_users').fetchone()[0] > 0:
            return {'already_seeded': True}
        branches=[('BR-PP','Phnom Penh HQ','Phnom Penh'),('BR-KPC','Kampong Cham','Kampong Cham'),('BR-TK','Takeo','Takeo'),('BR-BTB','Battambang','Battambang'),('BR-SR','Siem Reap','Siem Reap')]
        for code,name,prov in branches:c.execute('INSERT INTO tbl_branches VALUES(?,?,?,?,?,?,?)',(code,code,name,prov,'Cambodia',name+' Manager','active'))
        users=[('fco.sokha','Sokha','field_officer','maker'),('uw.dara','Dara','underwriter','checker'),('rcc.vanna','Vanna','committee','checker'),('fin.bopha','Bopha','finance','checker'),('admin.kosal','Kosal','admin','checker'),('aud.nbc','NBC Auditor','auditor','readonly')]
        for i,(u,n,r,l) in enumerate(users):c.execute('INSERT INTO tbl_users VALUES(?,?,?,?,?,?,?,?,?,?)',(f'U{i+1}',u,n,r,l,'BR-PP',u+'@ccm.kh',hash_password('ccm2026'),'active',now))
        for i in range(10):
            bid=f'B{i+1}'; cif=f'107007{i+1:02}'; br='BR-'+['PP','KPC','TK','BTB','SR'][i%5]
            is_auth = i < 8
            c.execute(
                'INSERT INTO tbl_borrowers(borrower_id,client_record_id,cif_no,customer_type,customer_category,full_name,short_name,national_id,nationality,id_expiry_date,phone,gender,branch_id,village,district,province,monthly_income_usd,monthly_expense_usd,existing_debt_usd,kyc_status,kyc_reference,aml_status,record_status,auth_status,maker_id,checker_id,authorized_at,created_by,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                (bid,f'CBR-{i+1:04}',cif,'Individual','INDIV',f'Borrower {i+1}',f'BORROWER {i+1}',f'KHNID{i+1:08}','KH','2030-12-31',f'85512{i:06}','F' if i%2 else 'M',br,f'Village {i+1}','District','Cambodia',500+i*50,200,0,'verified' if is_auth else 'pending',f'KYC-KH-{i+1:04}','clear','Open','Authorized' if is_auth else 'Unauthorized','U1','U2' if is_auth else None,now if is_auth else None,'U1',now)
            )
            acc_no=f'001-01-{cif}-001'
            c.execute(
                'INSERT INTO tbl_customer_accounts(account_id,account_no,borrower_id,cif_no,branch_id,currency,account_class,balance_usd,nominee_name,nominee_relationship,standing_instruction,account_status,record_status,auth_status,maker_id,checker_id,authorized_at,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                (f'ACC-{i+1}',acc_no,bid,cif,br,'USD','SAV_KH' if i%2==0 else 'LOAN_SETTLE',250.0+i*125.0,f'Family Nominee {i+1}','Spouse',1,'Active','Open','Authorized' if is_auth else 'Unauthorized','U1','U4' if is_auth else None,now if is_auth else None,now)
            )
        c.execute('INSERT INTO tbl_credit_rules VALUES(?,?,?,?,?)',('dti_limit',json.dumps(.45),1,'U5',now)); c.execute('INSERT INTO tbl_credit_rules VALUES(?,?,?,?,?)',('dscr_min',json.dumps(1.0),1,'U5',now))
        for gi in range(2):
            c.execute('INSERT INTO tbl_solidarity_groups VALUES(?,?,?,?,?,?,?)',(f'G{gi+1}',f'Group {gi+1}','BR-PP',f'B{gi*5+1}',5,'active',now))
            for j in range(5):c.execute('INSERT INTO tbl_group_members VALUES(?,?,?,?)',(f'G{gi+1}',f'B{gi*5+j+1}','leader' if j==0 else 'member',now))
        c.commit()
        for i,step in enumerate((2,4,5,8,10)):
            borrower=f'B{i+1}'; cif=f'107007{i+1:02}'; acc_no=f'001-01-{cif}-001'; loan=f'L{i+1}'; amt=1000+i*250
            is_disbursed = step >= 9
            c.execute(
                'INSERT INTO tbl_loans(loan_id,client_record_id,borrower_id,cif_no,settlement_account_no,group_id,branch_id,product_type,currency,amount_usd,term_months,interest_rate_pct,repayment_method,scoring_strategy,dti_ratio,dscr_ratio,risk_band,status,decline_reason,current_step,cp_verified,dpd_days,nbc_classification,provision_rate_pct,provision_amount_usd,interest_in_suspense,maker_id,checker_id,flexcube_account_no,disbursed_at,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                (loan,f'LOAN-{i+1}',borrower,cif,acc_no if step>=8 else None,f'G{1+i//3}','BR-PP','microenterprise','USD',amt,12,18,'declining','StandardDTI',.2,1.4,'low','active' if is_disbursed else 'in_progress',None,step,1 if is_disbursed else 0,0,'Normal',1.0,round(amt*0.01,2) if is_disbursed else 0,0,'U1','U2',f'FC-KH-{1000+i}' if step>=8 else None,now if is_disbursed else None,now,now)
            )
            for no,(key,name,track,owner) in enumerate(STEPS,1):c.execute('INSERT INTO tbl_loan_workflow VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(loan,no,key,name,track,owner,'completed' if no<step else 'in_progress' if no==step else 'pending','U1' if no<step else None,'Sokha' if no<step else None,'Seeded workflow', '{}',now if no<step else None))
            if step>=10:
                for item in generate_schedule(amt,18,12,'declining',now[:10]):c.execute('INSERT INTO tbl_schedules VALUES(?,?,?,?,?,?,?,?,?)',(f'{loan}-S{item["installment_no"]}',loan,item['installment_no'],item['due_date'],item['principal_usd'],item['interest_usd'],item['total_due_usd'],0,'due'))
                c.execute('INSERT INTO tbl_repayments VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(f'R{i+1}',f'REPAY-{i+1}',loan,1,100,'USD','casa_auto_debit',f'CASA-{i+1}','U1',1,'reconciled',now))
                c.execute('INSERT INTO tbl_gl_entries(event_code,loan_id,account_no,dr_gl_code,dr_gl_name,cr_gl_code,cr_gl_name,amount_usd,currency,narration,actor_id,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',('DSBR',loan,acc_no,'120100','LOAN_PRINCIPAL_ASSET','210100','CUST_CASA_SETTLEMENT',amt,'USD',f'Disbursement of {loan} to CASA {acc_no}','U4',now))
                c.execute('INSERT INTO tbl_gl_entries(event_code,loan_id,account_no,dr_gl_code,dr_gl_name,cr_gl_code,cr_gl_name,amount_usd,currency,narration,actor_id,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',('REPY',loan,acc_no,'210100','CUST_CASA_SETTLEMENT','120100','LOAN_PRINCIPAL_ASSET',100,'USD',f'Installment #1 repayment via CASA {acc_no}','U1',now))
            append_audit(c,'loan.seeded','loan',loan,{'user_id':'U5','role':'admin','branch_id':'BR-PP'},{'step':step})
        return {'branches':5,'users':6,'borrowers':10,'accounts':10,'groups':2,'loans':5}
