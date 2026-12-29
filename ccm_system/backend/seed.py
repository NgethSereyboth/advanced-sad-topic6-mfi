"""Deterministic demo data for the CCM platform."""
import json
from . import db
from .security import hash_password
from .audit import append_audit
from .amortization import generate_schedule

STEPS=[('1-origination','Origination & Application','business_credit','maker'),('2-kyc','KYC & Document Verification','business_credit','maker'),('3-bureau-aml','CBC Bureau & AML Screening','business_credit','checker'),('4-appraisal','Credit Appraisal & Scoring','business_credit','maker'),('5-approval','Credit Decision & Approval','business_credit','checker'),('6-offer-agreement','Offer & Loan Agreement','business_credit','maker'),('7-collateral','Collateral Perfection','business_credit','maker'),('8-booking','FLEXCUBE Account Booking','operations_core','checker'),('9-disbursement','Disbursement & Schedule','operations_core','checker'),('10-repayment','Repayment Collection','operations_core','maker'),('11-monitoring','DPD Aging & NPL Monitoring','operations_core','checker'),('12-close-recover','Closure & Collateral Release','operations_core','checker')]
def seed_database(reset: bool=False) -> dict:
    db.init_db(reset); now=db.utc_now()
    with db.get_conn() as c:
        if not reset and c.execute('SELECT COUNT(*) FROM tbl_users').fetchone()[0] > 0:
            return {'already_seeded': True}
        branches=[('BR-PP','Phnom Penh HQ','Phnom Penh'),('BR-KPC','Kampong Cham','Kampong Cham'),('BR-TK','Takeo','Takeo'),('BR-BTB','Battambang','Battambang'),('BR-SR','Siem Reap','Siem Reap')]
        for code,name,prov in branches:c.execute('INSERT INTO tbl_branches VALUES(?,?,?,?,?,?,?)',(code,code,name,prov,'Cambodia',name+' Manager','active'))
        users=[('fco.sokha','Sokha','field_officer','maker'),('uw.dara','Dara','underwriter','checker'),('rcc.vanna','Vanna','committee','checker'),('fin.bopha','Bopha','finance','checker'),('admin.kosal','Kosal','admin','checker'),('aud.nbc','NBC Auditor','auditor','readonly')]
        for i,(u,n,r,l) in enumerate(users):c.execute('INSERT INTO tbl_users VALUES(?,?,?,?,?,?,?,?,?,?)',(f'U{i+1}',u,n,r,l,'BR-PP',u+'@ccm.kh',hash_password('ccm2026'),'active',now))
        for i in range(10):c.execute('INSERT INTO tbl_borrowers VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(f'B{i+1}',f'CBR-{i+1:04}',f'Borrower {i+1}',f'KHNID{i+1:08}',f'85512{i:06}', 'F' if i%2 else 'M','BR-'+['PP','KPC','TK','BTB','SR'][i%5],f'Village {i+1}','District','Cambodia',500+i*50,200,0,'verified','U1',now))
        c.execute('INSERT INTO tbl_credit_rules VALUES(?,?,?,?,?)',('dti_limit',json.dumps(.45),1,'U5',now)); c.execute('INSERT INTO tbl_credit_rules VALUES(?,?,?,?,?)',('dscr_min',json.dumps(1.0),1,'U5',now))
        for gi in range(2):
            c.execute('INSERT INTO tbl_solidarity_groups VALUES(?,?,?,?,?,?,?)',(f'G{gi+1}',f'Group {gi+1}','BR-PP',f'B{gi*5+1}',5,'active',now))
            for j in range(5):c.execute('INSERT INTO tbl_group_members VALUES(?,?,?,?)',(f'G{gi+1}',f'B{gi*5+j+1}','leader' if j==0 else 'member',now))
        c.commit()
        for i,step in enumerate((2,4,5,8,10)):
            borrower=f'B{i+1}'; loan=f'L{i+1}'; c.execute('INSERT INTO tbl_loans VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(loan,f'LOAN-{i+1}',borrower,f'G{1+i//3}','BR-PP','microenterprise','USD',1000+i*250,12,18,'declining','StandardDTI',.2,1.4,'low','in_progress',step,'U1','U2',f'FC-{1000+i}' if step>=8 else None,None,now,now))
            for no,(key,name,track,owner) in enumerate(STEPS,1):c.execute('INSERT INTO tbl_loan_workflow VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(loan,no,key,name,track,owner,'completed' if no<step else 'in_progress' if no==step else 'pending','U1' if no<step else None,'Sokha' if no<step else None,'Seeded workflow', '{}',now if no<step else None))
            if step>=10:
                for item in generate_schedule(1000+i*250,18,12,'declining',now[:10]):c.execute('INSERT INTO tbl_schedules VALUES(?,?,?,?,?,?,?,?,?)',(f'{loan}-S{item["installment_no"]}',loan,item['installment_no'],item['due_date'],item['principal_usd'],item['interest_usd'],item['total_due_usd'],0,'due'))
                c.execute('INSERT INTO tbl_repayments VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(f'R{i+1}',f'REPAY-{i+1}',loan,1,100,'USD','mobile',f'MOB-{i+1}','U1',1,'reconciled',now))
            append_audit(c,'loan.seeded','loan',loan,{'user_id':'U5','role':'admin','branch_id':'BR-PP'},{'step':step})
        return {'branches':5,'users':6,'borrowers':10,'groups':2,'loans':5}
