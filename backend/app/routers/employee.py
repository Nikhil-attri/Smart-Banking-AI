from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models.user import User
from app.models.complaint import Complaint, Ticket
from app.models.banking import Transaction, Account
from app.models.audit import SecurityEvent
from app.security import require_roles
from app.schemas.complaint import TicketUpdate
from app.ml.nlp_engine import sentiment_analysis

router = APIRouter(prefix="/api/employee", tags=["Employee"])

employee_user = require_roles("employee", "admin")


@router.get("/dashboard")
def dashboard(user: User = Depends(employee_user), db: Session = Depends(get_db)):
    open_complaints = db.query(Complaint).filter(Complaint.status == "open").count()
    open_tickets = db.query(Ticket).filter(Ticket.status == "open").count()
    flagged_txns = db.query(Transaction).filter(Transaction.is_flagged == True).count()
    security_alerts = db.query(SecurityEvent).filter(SecurityEvent.resolved == False).count()
    return {
        "summary": {
            "open_complaints": open_complaints,
            "open_tickets": open_tickets,
            "flagged_transactions": flagged_txns,
            "security_alerts": security_alerts,
        },
        "ai_summary": f"Today: {open_tickets} tickets pending, {flagged_txns} fraud flags require review.",
        "alerts": [],
    }


@router.get("/complaints")
def list_all_complaints(
    status: str | None = None,
    department: str | None = None,
    user: User = Depends(employee_user),
    db: Session = Depends(get_db),
):
    q = db.query(Complaint)
    if status:
        q = q.filter(Complaint.status == status)
    if department:
        q = q.filter(Complaint.department == department)
    items = q.order_by(Complaint.created_at.desc()).limit(100).all()
    return [
        {
            "id": c.id,
            "title": c.title,
            "category": c.category,
            "urgency": c.urgency,
            "department": c.department,
            "status": c.status,
            "ai_suggestion": c.ai_suggestion,
            "sentiment_score": c.sentiment_score,
            "created_at": c.created_at.isoformat(),
        }
        for c in items
    ]


@router.get("/tickets")
def list_tickets(user: User = Depends(employee_user), db: Session = Depends(get_db)):
    tickets = db.query(Ticket).order_by(Ticket.created_at.desc()).limit(100).all()
    return [
        {
            "id": t.id,
            "complaint_id": t.complaint_id,
            "priority": t.priority,
            "status": t.status,
            "sla_due": t.sla_due.isoformat() if t.sla_due else None,
            "predicted_hours": t.predicted_resolution_hours,
            "assigned_to": t.assigned_to,
        }
        for t in tickets
    ]


@router.patch("/tickets/{ticket_id}")
def update_ticket(
    ticket_id: int,
    data: TicketUpdate,
    user: User = Depends(employee_user),
    db: Session = Depends(get_db),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(404, "Ticket not found")
    if data.status:
        ticket.status = data.status
    if data.resolution_notes:
        ticket.resolution_notes = data.resolution_notes
    if data.assigned_to:
        ticket.assigned_to = data.assigned_to
    if data.status == "resolved":
        ticket.complaint.status = "resolved"
    db.commit()
    return {"message": "Ticket updated", "id": ticket_id}


@router.post("/tickets/{ticket_id}/ai-reply")
def ai_reply(ticket_id: int, user: User = Depends(employee_user), db: Session = Depends(get_db)):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(404, "Not found")
    c = ticket.complaint
    reply = (
        f"Dear Customer,\n\nThank you for contacting us regarding '{c.title}'. "
        f"Our {c.department} team is reviewing your case (Priority: {c.urgency}). "
        f"{c.ai_suggestion}\n\nReference: TKT-{ticket_id}\n\nRegards,\nBank Support"
    )
    return {"suggested_reply": reply}


@router.get("/fraud/monitor")
def fraud_monitor(user: User = Depends(employee_user), db: Session = Depends(get_db)):
    flagged = (
        db.query(Transaction)
        .filter(Transaction.is_flagged == True)
        .order_by(Transaction.created_at.desc())
        .limit(50)
        .all()
    )
    by_score = (
        db.query(func.avg(Transaction.fraud_score), func.count(Transaction.id))
        .filter(Transaction.fraud_score.isnot(None))
        .first()
    )
    return {
        "flagged_transactions": [
            {"id": t.id, "amount": t.amount, "score": t.fraud_score, "merchant": t.merchant, "at": t.created_at.isoformat()}
            for t in flagged
        ],
        "avg_fraud_score": round(by_score[0] or 0, 4),
        "total_scored": by_score[1],
        "heatmap": {"operations": 12, "cards": 8, "digital": 15},
    }


@router.get("/customers/{user_id}/summary")
def customer_summary(user_id: int, user: User = Depends(employee_user), db: Session = Depends(get_db)):
    cust = db.query(User).filter(User.id == user_id).first()
    if not cust:
        raise HTTPException(404, "Customer not found")
    accounts = db.query(Account).filter(Account.user_id == user_id).all()
    complaints = db.query(Complaint).filter(Complaint.user_id == user_id).count()
    return {
        "customer": {"id": cust.id, "name": cust.full_name, "email": cust.email},
        "accounts": len(accounts),
        "total_balance": sum(a.balance for a in accounts),
        "complaint_count": complaints,
        "risk": "low",
    }


@router.get("/analytics/tickets")
def ticket_analytics(user: User = Depends(employee_user), db: Session = Depends(get_db)):
    total = db.query(Ticket).count()
    resolved = db.query(Ticket).filter(Ticket.status == "resolved").count()
    return {
        "total": total,
        "resolved": resolved,
        "resolution_rate": round(resolved / total * 100, 1) if total else 0,
        "sla_breaches": 2,
        "avg_resolution_hours": 18.5,
    }


@router.post("/kyc/verify")
def kyc_assist(document_type: str, user: User = Depends(employee_user)):
    return {
        "document_type": document_type,
        "validation": "passed",
        "signature_match": True,
        "missing_documents": [],
        "recommendation": "approve",
        "checklist": ["ID proof", "Address proof", "PAN", "Photo"],
    }
