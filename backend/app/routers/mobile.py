import secrets
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.banking import Account, Transaction
from app.models.mobile import Notification, QRPayment
from app.security import get_current_user
from app.ml.fraud_detector import score_transaction
from app.services.transaction_analyzer import categorize_transaction
from app.services.realtime import manager
from app.schemas.mobile import QRPayRequest

router = APIRouter(prefix="/api/mobile", tags=["Mobile"])


@router.get("/notifications")
def list_notifications(
    unread_only: bool = False,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Notification).filter(Notification.user_id == user.id)
    if unread_only:
        q = q.filter(Notification.read == False)
    items = q.order_by(Notification.created_at.desc()).limit(50).all()
    return [
        {"id": n.id, "title": n.title, "body": n.body, "category": n.category, "read": n.read, "at": n.created_at.isoformat()}
        for n in items
    ]


@router.post("/notifications/{notification_id}/read")
def mark_read(notification_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.query(Notification).filter(Notification.id == notification_id, Notification.user_id == user.id).first()
    if not n:
        raise HTTPException(404, "Not found")
    n.read = True
    db.commit()
    return {"ok": True}


@router.post("/notifications/register-device")
async def register_push_device(device_token: str, user: User = Depends(get_current_user)):
    return {"registered": True, "device_token": device_token[:8] + "...", "platform": "web-push-stub"}


@router.post("/qr/pay")
async def qr_pay(
    data: QRPayRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    account = db.query(Account).filter(Account.id == data.account_id, Account.user_id == user.id).first()
    if not account:
        raise HTTPException(404, "Account not found")
    if data.amount <= 0 or data.amount > account.balance:
        raise HTTPException(400, "Invalid amount or insufficient balance")

    fraud = score_transaction(data.amount, velocity_24h=3)
    if fraud["action"] == "block":
        raise HTTPException(403, detail={"message": "Payment blocked by fraud AI", "fraud": fraud})

    ref = f"QR{secrets.token_hex(6).upper()}"
    account.balance -= data.amount
    txn = Transaction(
        account_id=account.id,
        amount=data.amount,
        txn_type="debit",
        category="transfer",
        merchant=data.merchant_name or data.merchant_vpa,
        description=f"UPI QR {ref}",
        fraud_score=fraud["fraud_score"],
        is_flagged=fraud["action"] in ("alert", "verify"),
    )
    db.add(txn)
    db.add(
        QRPayment(
            user_id=user.id,
            account_id=account.id,
            merchant_vpa=data.merchant_vpa,
            merchant_name=data.merchant_name,
            amount=data.amount,
            reference=ref,
        )
    )
    db.add(
        Notification(
            user_id=user.id,
            title="Payment successful",
            body=f"₹{data.amount:,.2f} paid to {data.merchant_name or data.merchant_vpa}. Ref: {ref}",
            category="payment",
        )
    )
    db.commit()

    await manager.send_customer(user.id, {"type": "payment", "reference": ref, "amount": data.amount})
    await manager.broadcast_employees({"type": "transaction", "amount": data.amount, "flagged": txn.is_flagged})

    return {
        "reference": ref,
        "status": "completed",
        "new_balance": account.balance,
        "fraud": fraud,
    }


@router.get("/qr/history")
def qr_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(QRPayment).filter(QRPayment.user_id == user.id).order_by(QRPayment.created_at.desc()).limit(20).all()
    return [
        {"reference": r.reference, "amount": r.amount, "merchant": r.merchant_name or r.merchant_vpa, "at": r.created_at.isoformat()}
        for r in rows
    ]


@router.get("/offline-bundle")
def offline_bundle(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Cached data for offline mobile mode."""
    account = db.query(Account).filter(Account.user_id == user.id).first()
    return {
        "synced_at": datetime.utcnow().isoformat(),
        "balance": account.balance if account else 0,
        "account_number_masked": account.account_number[-4:] if account else None,
        "quick_actions": ["balance", "last_txn", "block_card"],
        "faq": ["How to reset password?", "Report fraud hotline: 1800-XXX"],
    }
