from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.complaint import Complaint, Ticket
from app.security import get_current_user
from app.schemas.complaint import ComplaintCreate, ComplaintResponse, TicketUpdate
from app.ml.nlp_engine import classify_complaint

router = APIRouter(prefix="/api/complaints", tags=["Complaints"])


def _ai_suggestion(category: str, urgency: str) -> str:
    suggestions = {
        "card": "Verify last 3 transactions and check for merchant holds. Escalate if unauthorized.",
        "transaction": "Review settlement timeline (T+1 for UPI). Initiate reversal if duplicate.",
        "loan": "Check EMI debit date and outstanding principal statement.",
        "account": "Validate KYC status and unlock after OTP verification.",
        "service": "Schedule branch callback within 24 hours.",
        "general": "Acknowledge receipt and assign to customer care tier 1.",
    }
    base = suggestions.get(category, suggestions["general"])
    if urgency == "critical":
        return f"PRIORITY: {base} Escalate to supervisor immediately."
    return base


@router.post("", response_model=ComplaintResponse)
def submit_complaint(
    data: ComplaintCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    dup = (
        db.query(Complaint)
        .filter(Complaint.user_id == user.id, Complaint.title == data.title, Complaint.status == "open")
        .first()
    )
    if dup:
        raise HTTPException(409, "Duplicate open complaint detected", headers={"X-Duplicate-Id": str(dup.id)})

    classification = classify_complaint(data.description)
    complaint = Complaint(
        user_id=user.id,
        title=data.title,
        description=data.description,
        category=classification["category"],
        urgency=classification["urgency"],
        sentiment_score=classification["sentiment"]["score"],
        department=classification["department"],
        ai_suggestion=_ai_suggestion(classification["category"], classification["urgency"]),
    )
    db.add(complaint)
    db.flush()

    sla_hours = {"critical": 4, "high": 24, "medium": 48}.get(classification["urgency"], 72)
    ticket = Ticket(
        complaint_id=complaint.id,
        priority=classification["urgency"],
        sla_due=datetime.utcnow() + timedelta(hours=sla_hours),
        predicted_resolution_hours=sla_hours * 0.8,
        status="open",
    )
    db.add(ticket)
    db.commit()
    db.refresh(complaint)
    return complaint


@router.get("", response_model=list[ComplaintResponse])
def list_complaints(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Complaint).filter(Complaint.user_id == user.id).order_by(Complaint.created_at.desc()).all()


@router.get("/{complaint_id}")
def get_complaint(complaint_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    c = db.query(Complaint).filter(Complaint.id == complaint_id, Complaint.user_id == user.id).first()
    if not c:
        raise HTTPException(404, "Complaint not found")
    tickets = db.query(Ticket).filter(Ticket.complaint_id == c.id).all()
    return {
        "complaint": ComplaintResponse.model_validate(c),
        "tickets": [{"id": t.id, "status": t.status, "priority": t.priority, "sla_due": t.sla_due} for t in tickets],
    }
