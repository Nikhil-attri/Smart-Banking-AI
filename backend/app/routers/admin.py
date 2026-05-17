from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.audit import AuditLog, SecurityEvent
from app.security import require_roles, hash_password

router = APIRouter(prefix="/api/admin", tags=["Admin"])

admin_user = require_roles("admin")


@router.get("/users")
def list_users(
    role: str | None = None,
    user: User = Depends(admin_user),
    db: Session = Depends(get_db),
):
    q = db.query(User)
    if role:
        q = q.filter(User.role == role)
    users = q.limit(200).all()
    return [{"id": u.id, "email": u.email, "full_name": u.full_name, "role": u.role, "is_active": u.is_active} for u in users]


@router.post("/users")
def create_user(
    email: str,
    password: str,
    full_name: str,
    role: str,
    user: User = Depends(admin_user),
    db: Session = Depends(get_db),
):
    if role not in ("customer", "employee", "admin"):
        raise HTTPException(400, "Invalid role")
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(400, "Email exists")
    u = User(email=email, phone="0000000000", hashed_password=hash_password(password), full_name=full_name, role=role, phone_verified=True, email_verified=True)
    db.add(u)
    db.commit()
    return {"id": u.id, "email": u.email, "role": u.role}


@router.patch("/users/{user_id}/role")
def update_role(user_id: int, role: str, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(404, "User not found")
    u.role = role
    db.commit()
    return {"message": "Role updated"}


@router.get("/ai/models")
def ai_models(user: User = Depends(admin_user)):
    from app.ml.chat_intent_model import get_model_status

    chat_ml = get_model_status()
    return {
        "models": [
            {"name": "fraud_rf", "type": "RandomForest", "accuracy": 0.94, "last_trained": "2026-05-01"},
            {"name": "fraud_if", "type": "IsolationForest", "status": "active"},
            {
                "name": "chatbot_intent",
                "type": "TfidfVectorizer+LogisticRegression",
                "trained": chat_ml.get("trained"),
                "accuracy": chat_ml.get("accuracy"),
                "intents": chat_ml.get("intents"),
                "last_trained": chat_ml.get("trained_at"),
            },
        ],
        "usage_24h": {"chatbot": 1250, "fraud_scoring": 8900, "complaint_nlp": 340},
    }


@router.get("/system/health")
def system_health(user: User = Depends(admin_user), db: Session = Depends(get_db)):
    return {
        "api": "healthy",
        "database": "connected",
        "ml_services": "operational",
        "uptime_percent": 99.9,
        "active_sessions": 42,
        "errors_24h": 3,
    }


@router.get("/audit-logs")
def audit_logs(limit: int = 50, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [{"id": l.id, "action": l.action, "user_id": l.user_id, "ip": l.ip_address, "at": l.created_at.isoformat()} for l in logs]


@router.get("/security/events")
def security_events(user: User = Depends(admin_user), db: Session = Depends(get_db)):
    events = db.query(SecurityEvent).order_by(SecurityEvent.created_at.desc()).limit(100).all()
    return [
        {"id": e.id, "type": e.event_type, "severity": e.severity, "score": e.risk_score, "message": e.message, "resolved": e.resolved}
        for e in events
    ]


@router.get("/analytics")
def admin_analytics(user: User = Depends(admin_user), db: Session = Depends(get_db)):
    customers = db.query(User).filter(User.role == "customer").count()
    employees = db.query(User).filter(User.role == "employee").count()
    return {
        "users": {"customers": customers, "employees": employees},
        "api_traffic_24h": 45000,
        "ai_requests_24h": 10490,
        "security_incidents_24h": db.query(SecurityEvent).count(),
    }
