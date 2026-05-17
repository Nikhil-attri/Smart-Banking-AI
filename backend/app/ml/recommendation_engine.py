"""Financial recommendations and health score."""
from typing import Any


def financial_health_score(
    balance: float,
    monthly_income: float,
    monthly_expenses: float,
    savings_rate: float,
    loan_burden_ratio: float,
) -> dict:
    score = 50.0
    if monthly_income > 0:
        expense_ratio = monthly_expenses / monthly_income
        if expense_ratio < 0.5:
            score += 20
        elif expense_ratio < 0.7:
            score += 10
        else:
            score -= 15
    if savings_rate > 0.2:
        score += 15
    elif savings_rate > 0.1:
        score += 8
    if loan_burden_ratio < 0.3:
        score += 10
    elif loan_burden_ratio > 0.5:
        score -= 10
    if balance > monthly_expenses * 3:
        score += 5
    score = max(0, min(100, score))
    grade = "A" if score >= 80 else "B" if score >= 65 else "C" if score >= 50 else "D"
    return {"score": round(score, 1), "grade": grade}


def generate_recommendations(
    spending_by_category: dict[str, float],
    balance: float,
    goals: list[str] | None = None,
) -> list[dict[str, Any]]:
    recs: list[dict[str, Any]] = []
    total = sum(spending_by_category.values()) or 1
    for cat, amt in sorted(spending_by_category.items(), key=lambda x: -x[1]):
        pct = amt / total
        if pct > 0.35:
            recs.append({
                "type": "spending_alert",
                "message": f"You spent {pct*100:.0f}% on {cat}. Consider setting a budget.",
                "priority": "medium",
            })
    if balance > 50000:
        recs.append({
            "type": "investment",
            "message": "Consider a fixed deposit or mutual fund SIP for better returns.",
            "priority": "low",
        })
    if balance < 10000:
        recs.append({
            "type": "savings",
            "message": "Enable auto-sweep to build your emergency fund.",
            "priority": "high",
        })
    for goal in goals or []:
        recs.append({
            "type": "goal",
            "message": f"Track progress toward: {goal}",
            "priority": "medium",
        })
    return recs[:8]
