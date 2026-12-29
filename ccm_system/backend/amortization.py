"""Loan repayment schedule calculations."""
from datetime import date
import calendar
def generate_schedule(principal: float, annual_rate_pct: float, term_months: int, method: str='declining', start_date: str|None=None) -> list[dict]:
    if principal<=0 or term_months<=0: raise ValueError('Principal and term must be positive')
    if method not in {'flat','declining','seasonal'}: raise ValueError('Unsupported repayment method')
    base=date.fromisoformat(start_date) if start_date else date.today(); rate=annual_rate_pct/1200; out=[]; balance=principal
    for n in range(1,term_months+1):
        month=(base.month-1+n)%12+1; year=base.year+(base.month-1+n)//12; due=date(year,month,min(base.day,calendar.monthrange(year,month)[1])).isoformat()
        p=principal/term_months; interest=(principal if method=='flat' else balance)*rate
        if method=='seasonal': p=principal/term_months*(1.5 if n%3==0 else .75)
        if n==term_months: p=balance
        out.append({'installment_no':n,'due_date':due,'principal_usd':round(p,2),'interest_usd':round(interest,2),'total_due_usd':round(p+interest,2)}); balance=max(0,balance-p)
    return out
