"""Financial advisor: EMI, tax estimate, goals, loan eligibility."""
from typing import Any


def calculate_emi(principal: float, annual_rate: float, tenure_months: int) -> dict:
    r = annual_rate / 12 / 100
    if r == 0:
        emi = principal / tenure_months
    else:
        emi = principal * r * (1 + r) ** tenure_months / ((1 + r) ** tenure_months - 1)
    total = emi * tenure_months
    return {
        "emi": round(emi, 2),
        "total_payment": round(total, 2),
        "total_interest": round(total - principal, 2),
        "tenure_months": tenure_months,
    }


def tax_estimate(annual_income: float, regime: str = "new") -> dict:
    """Simplified India tax estimate (illustrative)."""
    if regime == "new":
        taxable = max(0, annual_income - 750000)
        if taxable <= 300000:
            tax = taxable * 0.05
        elif taxable <= 700000:
            tax = 15000 + (taxable - 300000) * 0.10
        else:
            tax = 55000 + (taxable - 700000) * 0.15
    else:
        taxable = max(0, annual_income - 250000)
        tax = taxable * 0.125 if taxable < 500000 else taxable * 0.2
    return {"estimated_tax": round(max(0, tax), 2), "regime": regime, "annual_income": annual_income}


def loan_eligibility(monthly_income: float, existing_emi: float, rate: float = 8.5, tenure: int = 240) -> dict:
    max_emi = monthly_income * 0.5 - existing_emi
    if max_emi <= 0:
        return {"eligible": False, "max_loan": 0, "max_emi": 0}
    r = rate / 12 / 100
    max_loan = max_emi * ((1 + r) ** tenure - 1) / (r * (1 + r) ** tenure)
    return {"eligible": True, "max_loan": round(max_loan, 2), "max_emi": round(max_emi, 2)}


def goal_plan(goal_amount: float, months: int, current_savings: float = 0) -> dict:
    remaining = max(0, goal_amount - current_savings)
    monthly = remaining / months if months else remaining
    return {
        "goal_amount": goal_amount,
        "months": months,
        "monthly_required": round(monthly, 2),
        "on_track": current_savings >= goal_amount * 0.1,
    }


def full_advisory(
    balance: float,
    monthly_income: float,
    monthly_expenses: float,
    goals: list[str] | None = None,
) -> dict[str, Any]:
    savings_rate = (monthly_income - monthly_expenses) / monthly_income if monthly_income else 0
    tips = []
    if savings_rate < 0.1:
        tips.append("Increase savings to at least 10% of income via auto-debit.")
    if balance > 100000:
        tips.append("Consider diversifying into FD and index funds.")
    if monthly_expenses > monthly_income * 0.7:
        tips.append("Reduce discretionary spending — currently above 70% of income.")
    return {
        "savings_rate_percent": round(savings_rate * 100, 1),
        "tips": tips,
        "goals": [goal_plan(500000, 36, balance * 0.2) for _ in (goals or ["emergency"])[:1]],
        "tax": tax_estimate(monthly_income * 12),
        "loan_eligibility": loan_eligibility(monthly_income, 0),
    }
