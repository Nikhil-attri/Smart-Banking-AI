from collections import defaultdict
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from app.models.banking import Transaction

CATEGORY_KEYWORDS = {
    "food": ["swiggy", "zomato", "restaurant", "cafe", "food"],
    "fuel": ["petrol", "diesel", "fuel", "hp", "ioc"],
    "shopping": ["amazon", "flipkart", "myntra", "mall", "store"],
    "utilities": ["electric", "water", "gas", "bill"],
    "subscription": ["netflix", "spotify", "subscription", "prime"],
    "transfer": ["neft", "imps", "upi", "transfer"],
}


def categorize_transaction(merchant: str | None, description: str | None) -> str:
    text = f"{merchant or ''} {description or ''}".lower()
    for cat, keywords in CATEGORY_KEYWORDS.items():
        if any(k in text for k in keywords):
            return cat
    return "other"


def analyze_spending(db: Session, account_id: int, days: int = 30) -> dict:
    since = datetime.utcnow() - timedelta(days=days)
    txns = (
        db.query(Transaction)
        .filter(Transaction.account_id == account_id, Transaction.created_at >= since)
        .all()
    )
    by_category: dict[str, float] = defaultdict(float)
    debits = []
    merchants_seen: dict[str, list] = defaultdict(list)

    for t in txns:
        if t.txn_type != "debit":
            continue
        cat = t.category or categorize_transaction(t.merchant, t.description)
        by_category[cat] += t.amount
        debits.append(t)
        key = f"{t.merchant}_{t.amount}"
        merchants_seen[key].append(t)

    duplicates = [k for k, v in merchants_seen.items() if len(v) > 1]
    subscriptions = [c for c, amt in by_category.items() if c == "subscription" or "subscription" in c]

    prev_since = since - timedelta(days=days)
    prev_txns = (
        db.query(Transaction)
        .filter(
            Transaction.account_id == account_id,
            Transaction.created_at >= prev_since,
            Transaction.created_at < since,
            Transaction.txn_type == "debit",
        )
        .all()
    )
    prev_total = sum(t.amount for t in prev_txns)
    curr_total = sum(by_category.values())
    change_pct = ((curr_total - prev_total) / prev_total * 100) if prev_total else 0

    insights = []
    if change_pct > 15:
        insights.append(f"Spending is up {change_pct:.0f}% compared to last period.")
    elif change_pct < -10:
        insights.append(f"Great job — spending down {abs(change_pct):.0f}% vs last period.")
    for cat, amt in by_category.items():
        if curr_total and amt / curr_total > 0.3:
            insights.append(f"{cat.title()} accounts for {amt/curr_total*100:.0f}% of spending (₹{amt:,.0f}).")

    return {
        "period_days": days,
        "total_spent": round(curr_total, 2),
        "change_percent": round(change_pct, 1),
        "by_category": dict(by_category),
        "transaction_count": len(debits),
        "duplicate_payments_detected": len(duplicates),
        "subscriptions_detected": len(subscriptions),
        "insights": insights,
        "budget_suggestion": round(curr_total * 0.9, 2) if curr_total else 0,
    }
