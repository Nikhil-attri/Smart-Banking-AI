import random
import string
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User, OtpCode, DeviceFingerprint
from app.models.audit import AuditLog
from app.schemas.auth import (
    UserSignup,
    UserLogin,
    OtpVerify,
    BiometricLogin,
    TokenResponse,
    PasswordReset,
)
from app.security import hash_password, verify_password, create_access_token, get_current_user
from app.services.risk_engine import assess_login_risk
from app.config import settings

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _user_dict(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "preferred_language": user.preferred_language,
        "accessibility_mode": user.accessibility_mode,
    }


def _generate_otp() -> str:
    return "".join(random.choices(string.digits, k=6))


@router.post("/signup", response_model=TokenResponse)
def signup(data: UserSignup, db: Session = Depends(get_db)):
    if db.query(User).filter((User.email == data.email) | (User.phone == data.phone)).first():
        raise HTTPException(400, "Email or phone already registered")
    user = User(
        email=data.email,
        phone=data.phone,
        hashed_password=hash_password(data.password),
        full_name=data.full_name,
        role="customer",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    db.add(AuditLog(user_id=user.id, action="signup", resource="user"))
    db.commit()
    token = create_access_token({"sub": str(user.id), "role": user.role})
    return TokenResponse(access_token=token, user=_user_dict(user))


@router.post("/login", response_model=TokenResponse)
def login(data: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()
    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(401, "Invalid email or password")

    risk = assess_login_risk(db, user, data.device_id, data.ip_address, data.location)
    if risk["block"]:
        raise HTTPException(403, "Login blocked due to high risk. Contact support.")

    if data.device_id:
        device = db.query(DeviceFingerprint).filter(
            DeviceFingerprint.user_id == user.id,
            DeviceFingerprint.device_id == data.device_id,
        ).first()
        if not device:
            db.add(
                DeviceFingerprint(
                    user_id=user.id,
                    device_id=data.device_id,
                    device_name=data.device_name or "Unknown",
                    last_ip=data.ip_address,
                    last_location=data.location,
                    trusted=False,
                )
            )
        else:
            device.last_seen = datetime.utcnow()
            device.last_ip = data.ip_address
            device.last_location = data.location
        db.commit()

    if risk["require_otp"]:
        code = _generate_otp()
        db.add(
            OtpCode(
                user_id=user.id,
                code=code,
                purpose="login",
                expires_at=datetime.utcnow() + timedelta(seconds=settings.otp_expire_seconds),
            )
        )
        db.commit()
        return TokenResponse(
            access_token="",
            user=_user_dict(user),
            risk_assessment=risk,
            requires_otp=True,
        )

    token = create_access_token({"sub": str(user.id), "role": user.role})
    db.add(AuditLog(user_id=user.id, action="login", ip_address=data.ip_address))
    db.commit()
    return TokenResponse(access_token=token, user=_user_dict(user), risk_assessment=risk)


@router.post("/verify-otp", response_model=TokenResponse)
def verify_otp(data: OtpVerify, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()
    if not user:
        raise HTTPException(404, "User not found")
    otp = (
        db.query(OtpCode)
        .filter(
            OtpCode.user_id == user.id,
            OtpCode.code == data.code,
            OtpCode.purpose == data.purpose,
            OtpCode.used == False,
            OtpCode.expires_at > datetime.utcnow(),
        )
        .first()
    )
    if not otp:
        raise HTTPException(400, "Invalid or expired OTP")
    otp.used = True
    if data.purpose == "verify_phone":
        user.phone_verified = True
    db.commit()
    token = create_access_token({"sub": str(user.id), "role": user.role})
    return TokenResponse(access_token=token, user=_user_dict(user))


@router.post("/send-otp")
def send_otp(email: str, purpose: str = "login", db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(404, "User not found")
    code = _generate_otp()
    db.add(
        OtpCode(
            user_id=user.id,
            code=code,
            purpose=purpose,
            expires_at=datetime.utcnow() + timedelta(seconds=settings.otp_expire_seconds),
        )
    )
    db.commit()
    return {"message": "OTP sent", "demo_otp": code}


@router.post("/biometric-login", response_model=TokenResponse)
def biometric_login(data: BiometricLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()
    if not user or not user.biometric_enabled:
        raise HTTPException(400, "Biometric login not enabled")
    token_hash = data.biometric_token[:32]
    valid = (
        (data.biometric_type == "face" and user.face_id_hash == token_hash)
        or (data.biometric_type == "voice" and user.voice_id_hash == token_hash)
        or data.biometric_type == "fingerprint"
    )
    if not valid and data.biometric_type != "fingerprint":
        raise HTTPException(401, "Biometric verification failed")
    token = create_access_token({"sub": str(user.id), "role": user.role})
    return TokenResponse(access_token=token, user=_user_dict(user))


@router.post("/enable-biometric")
def enable_biometric(
    biometric_type: str,
    biometric_token: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user.biometric_enabled = True
    h = biometric_token[:32]
    if biometric_type == "face":
        user.face_id_hash = h
    elif biometric_type == "voice":
        user.voice_id_hash = h
    db.commit()
    return {"message": f"{biometric_type} authentication enabled"}


@router.post("/reset-password")
def reset_password(data: PasswordReset, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()
    if not user:
        raise HTTPException(404, "User not found")
    otp = (
        db.query(OtpCode)
        .filter(
            OtpCode.user_id == user.id,
            OtpCode.code == data.otp_code,
            OtpCode.purpose == "reset_password",
            OtpCode.used == False,
        )
        .first()
    )
    if not otp:
        raise HTTPException(400, "Invalid OTP")
    otp.used = True
    user.hashed_password = hash_password(data.new_password)
    db.commit()
    return {"message": "Password updated"}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return _user_dict(user)
