"""Credit decision strategies."""
STRATEGIES=['StandardDTI','GroupGuaranteeDTI','SeasonalCashFlowDTI']
def evaluate_credit(strategy_name: str, monthly_income: float, monthly_expense: float, existing_debt: float, proposed_emi: float, group_member_count: int=0) -> dict:
    income=max(monthly_income,1e-9); surplus=monthly_income-monthly_expense
    dti=(existing_debt+proposed_emi)/income; dscr=surplus/max(existing_debt+proposed_emi,1e-9)
    cap={'StandardDTI':.45,'GroupGuaranteeDTI':.55,'SeasonalCashFlowDTI':.5}.get(strategy_name,.45)
    if strategy_name=='GroupGuaranteeDTI' and group_member_count>=5: cap+=.05
    risk='low' if dti<=.30 and dscr>=1.5 else 'medium' if dti<=cap and dscr>=1 else 'high'
    decision='approve' if risk=='low' else 'committee_review' if risk=='medium' else 'decline'
    return {'strategy':strategy_name,'dti_ratio':round(dti,4),'dscr_ratio':round(dscr,4),'risk_band':risk,'recommended_decision':decision,'requires_committee':risk=='medium' or risk=='high','rationale':f'DTI {dti:.1%}; DSCR {dscr:.2f}; policy cap {cap:.0%}.'}
