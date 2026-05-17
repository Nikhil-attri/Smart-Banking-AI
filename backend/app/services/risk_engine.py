"""AI risk check for login and transactions."""
from sqlalchemy.orm import Session

from app.models.user import User, DeviceFingerprint
from app.models.audit import SecurityEvent


def assess_login_risk(
    db: Session,
    user: User,
    device_id: str | None,
    ip: str | None,
    location: str | None,
    failed_attempts: int = 0,
) -> dict:
    risk_score = 0.0
    factors: list[str] = []

    if failed_attempts >= 3:
        risk_score += 0.35
        factors.append("multiple_failed_attempts")

    if device_id:
        known = (
            db.query(DeviceFingerprint)
            .filter(DeviceFingerprint.user_id == user.id, DeviceFingerprint.device_id == device_id)
            .first()
        )
        if not known:
            risk_score += 0.25
            factors.append("unknown_device")
        elif not known.trusted:
            risk_score += 0.1
            factors.append("untrusted_device")
    else:
        risk_score += 0.15
        factors.append("no_device_id")

    if location and known and known.last_location and location != known.last_location:
        risk_score += 0.2
        factors.append("location_anomaly")

    level = "low"
    if risk_score >= 0.6:
        level = "high"
    elif risk_score >= 0.35:
        level = "medium"

    if level in ("medium", "high"):
        db.add(
            SecurityEvent(
                user_id=user.id,
                event_type="suspicious_login",
                severity=level,
                risk_score=min(risk_score, 1.0),
                message=f"Login risk factors: {', '.join(factors)}",
            )
        )
        db.commit()

    return {
        "risk_score": round(min(risk_score, 1.0), 3),
        "risk_level": level,
        "factors": factors,
        "require_otp": risk_score >= 0.35,
        "block": risk_score >= 0.85,
    }
