from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.banking import Account, Transaction, Loan, FixedDeposit
from app.security import get_current_user
from app.schemas.banking import ChatRequest, ChatResponse, TransactionCreate, FraudCheckRequest, FormGuidanceRequest, VoiceRequest
from app.services.chatbot import handle_chat_message
from app.services.transaction_analyzer import analyze_spending, categorize_transaction
from app.ml.fraud_detector import score_transaction
from app.ml.recommendation_engine import financial_health_score, generate_recommendations

router = APIRouter(prefix="/api/customer", tags=["Customer"])


@router.get("/accounts")
def get_accounts(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    accounts = db.query(Account).filter(Account.user_id == user.id).all()
    return [{"id": a.id, "account_number": a.account_number, "balance": a.balance, "type": a.account_type} for a in accounts]


@router.get("/transactions")
def get_transactions(
    account_id: int | None = None,
    limit: int = 20,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Transaction).join(Account).filter(Account.user_id == user.id)
    if account_id:
        q = q.filter(Transaction.account_id == account_id)
    txns = q.order_by(Transaction.created_at.desc()).limit(limit).all()
    return [
        {
            "id": t.id,
            "amount": t.amount,
            "type": t.txn_type,
            "category": t.category,
            "merchant": t.merchant,
            "fraud_score": t.fraud_score,
            "is_flagged": t.is_flagged,
            "created_at": t.created_at.isoformat(),
        }
        for t in txns
    ]


@router.post("/chat", response_model=ChatResponse)
def chat(
    req: ChatRequest,
    session_id: Optional[int] = Query(None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = handle_chat_message(db, user.id, req.message, req.language, session_id)
    return ChatResponse(
        response=result["response"],
        intent=result["intent"],
        confidence=result["confidence"],
        sentiment=result["sentiment"],
        data={
            **result.get("data", {}),
            "cards": result.get("cards", []),
            "suggestions": result.get("suggestions", []),
            "session_id": result.get("session_id"),
        },
    )


@router.get("/analytics/spending")
def spending_analytics(
    days: int = 30,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    account = db.query(Account).filter(Account.user_id == user.id).first()
    if not account:
        raise HTTPException(404, "No account found")
    return analyze_spending(db, account.id, days)


@router.get("/analytics/health")
def financial_health(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    account = db.query(Account).filter(Account.user_id == user.id).first()
    analysis = analyze_spending(db, account.id) if account else {"by_category": {}, "total_spent": 0}
    health = financial_health_score(
        balance=account.balance if account else 0,
        monthly_income=80000,
        monthly_expenses=analysis.get("total_spent", 30000),
        savings_rate=0.15,
        loan_burden_ratio=0.2,
    )
    recs = generate_recommendations(analysis.get("by_category", {}), account.balance if account else 0)
    return {"health": health, "recommendations": recs}


@router.get("/loans")
def get_loans(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    loans = db.query(Loan).filter(Loan.user_id == user.id).all()
    return [{"type": l.loan_type, "emi": l.emi, "outstanding": l.outstanding, "tenure": l.tenure_months} for l in loans]


@router.get("/deposits")
def get_deposits(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    fds = db.query(FixedDeposit).filter(FixedDeposit.user_id == user.id).all()
    return [{"type": f.fd_type, "amount": f.amount, "rate": f.rate, "maturity": f.maturity_date.isoformat()} for f in fds]


@router.post("/transactions")
def create_transaction(
    data: TransactionCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    account = db.query(Account).filter(Account.id == data.account_id, Account.user_id == user.id).first()
    if not account:
        raise HTTPException(404, "Account not found")
    fraud = score_transaction(
        data.amount,
        is_foreign=data.is_foreign,
        device_mismatch=bool(data.device_id and data.device_id != "trusted"),
        velocity_24h=5,
    )
    if fraud["action"] == "block":
        raise HTTPException(403, detail={"message": "Transaction blocked", "fraud": fraud})
    cat = categorize_transaction(data.merchant, data.description)
    txn = Transaction(
        account_id=account.id,
        amount=data.amount,
        txn_type=data.txn_type,
        category=cat,
        merchant=data.merchant,
        description=data.description,
        device_id=data.device_id,
        location=data.location,
        fraud_score=fraud["fraud_score"],
        is_flagged=fraud["action"] in ("alert", "verify"),
    )
    if data.txn_type == "debit":
        account.balance -= data.amount
    else:
        account.balance += data.amount
    db.add(txn)
    db.commit()
    return {"transaction_id": txn.id, "fraud": fraud, "new_balance": account.balance}


@router.post("/fraud/check")
def fraud_check(data: FraudCheckRequest, user: User = Depends(get_current_user)):
    return score_transaction(
        data.amount,
        device_mismatch=data.device_mismatch,
        is_foreign=data.is_foreign,
        velocity_24h=data.velocity_24h,
    )


FORM_FIELDS = {
    "account_opening": {
        "full_name": "Enter your legal name as on PAN/Aadhaar.",
        "pan": "10-character PAN (e.g. ABCDE1234F).",
        "aadhaar": "12-digit Aadhaar number for e-KYC.",
        "signature": "Sign in the box — must match bank records.",
    },
    "loan_application": {
        "income": "Monthly net income after tax.",
        "employment": "Employer name and years of service.",
        "loan_amount": "Requested principal in INR.",
    },
}


@router.post("/forms/guidance")
def form_guidance(req: FormGuidanceRequest):
    fields = FORM_FIELDS.get(req.form_type or "account_opening", {})
    if req.field_name:
        explanation = fields.get(req.field_name, "Field guidance not available for this field.")
    else:
        explanation = {"form": req.form_type or "account_opening", "fields": list(fields.keys()), "checklist": list(fields.keys()) + ["signature"]}
    return {
        "form_type": req.form_type,
        "field": req.field_name,
        "explanation": explanation,
        "voice_enabled": True,
        "language": req.language,
        "errors": [] if req.field_name else None,
    }


@router.post("/voice")
def voice_banking(req: VoiceRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if req.action == "transcribe":
        chat_result = handle_chat_message(db, user.id, req.text, req.language)
        return {"transcript": req.text, "response": chat_result["response"], "audio_url": None}
    return {
        "text": req.text,
        "audio_url": f"/api/static/tts?text={req.text[:50]}",
        "language": req.language,
    }


@router.patch("/accessibility")
def update_accessibility(mode: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user.accessibility_mode = mode
    db.commit()
    return {"accessibility_mode": mode}
