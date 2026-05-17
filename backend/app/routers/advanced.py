import hashlib
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.mobile import BlockchainRecord
from app.ml.computer_vision import detect_form, verify_face, verify_signature, scan_document
from app.services.financial_advisor import calculate_emi, full_advisory, goal_plan, loan_eligibility, tax_estimate
from app.security import get_current_user
from app.models.banking import Account
from app.services.transaction_analyzer import analyze_spending

router = APIRouter(prefix="/api/advanced", tags=["Advanced AI"])


class FaceVerify(BaseModel):
    capture_token: str


class SignatureVerify(BaseModel):
    reference_id: str
    sample_data: str


class DocumentScan(BaseModel):
    text_content: str


class GoalRequest(BaseModel):
    goal_amount: float
    months: int


class EmiRequest(BaseModel):
    principal: float
    annual_rate: float
    tenure_months: int


@router.post("/vision/form-detect")
def form_detect(image_hint: str | None = None, user: User = Depends(get_current_user)):
    return detect_form(image_hint)


@router.post("/vision/face-verify")
def face_verify(data: FaceVerify, user: User = Depends(get_current_user)):
    return verify_face(user.face_id_hash, data.capture_token)


@router.post("/vision/signature-verify")
def signature_verify(data: SignatureVerify, user: User = Depends(get_current_user)):
    return verify_signature(data.reference_id, data.sample_data)


@router.post("/vision/document-scan")
def document_scan(data: DocumentScan, user: User = Depends(get_current_user)):
    return scan_document(data.text_content)


@router.get("/advisor/full")
def advisor_full(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    account = db.query(Account).filter(Account.user_id == user.id).first()
    spending = analyze_spending(db, account.id) if account else {"total_spent": 30000}
    return full_advisory(
        balance=account.balance if account else 0,
        monthly_income=80000,
        monthly_expenses=spending.get("total_spent", 30000),
        goals=["emergency_fund", "home_down_payment"],
    )


@router.post("/advisor/emi")
def advisor_emi(data: EmiRequest, user: User = Depends(get_current_user)):
    return calculate_emi(data.principal, data.annual_rate, data.tenure_months)


@router.post("/advisor/goal")
def advisor_goal(data: GoalRequest, user: User = Depends(get_current_user)):
    return goal_plan(data.goal_amount, data.months)


@router.get("/advisor/tax")
def advisor_tax(annual_income: float = 960000, regime: str = "new", user: User = Depends(get_current_user)):
    return tax_estimate(annual_income, regime)


@router.get("/advisor/loan-eligibility")
def advisor_loan(monthly_income: float = 80000, existing_emi: float = 0, user: User = Depends(get_current_user)):
    return loan_eligibility(monthly_income, existing_emi)


@router.post("/blockchain/verify/{resource_type}/{resource_id}")
def blockchain_verify(
    resource_type: str,
    resource_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    payload = f"{resource_type}:{resource_id}:{user.id}:{datetime.utcnow().date()}"
    h = hashlib.sha256(payload.encode()).hexdigest()
    existing = db.query(BlockchainRecord).filter(
        BlockchainRecord.resource_type == resource_type,
        BlockchainRecord.resource_id == resource_id,
    ).first()
    if not existing:
        existing = BlockchainRecord(resource_type=resource_type, resource_id=resource_id, hash=h, verified=True)
        db.add(existing)
        db.commit()
    return {
        "verified": existing.verified,
        "hash": existing.hash,
        "ledger": "simulated-private-chain-v1",
        "timestamp": existing.created_at.isoformat(),
    }
