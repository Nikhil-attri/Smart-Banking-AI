from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.ml.phishing_detector import analyze_sms, analyze_url
from app.security import get_current_user
from app.models.user import User

router = APIRouter(prefix="/api/security", tags=["Security AI"])


class SmsCheck(BaseModel):
    text: str


class UrlCheck(BaseModel):
    url: str


@router.post("/check-sms")
def check_sms(data: SmsCheck, user: User = Depends(get_current_user)):
    return analyze_sms(data.text)


@router.post("/check-url")
def check_url(data: UrlCheck, user: User = Depends(get_current_user)):
    return analyze_url(data.url)


@router.get("/threat-intel/summary")
def threat_summary(user: User = Depends(get_current_user)):
    return {
        "active_campaigns": ["UPI refund scam", "KYC expiry phishing"],
        "blocked_urls_24h": 1240,
        "scam_sms_detected_24h": 89,
        "recommendation": "Never share OTP. Bank never asks for PIN via SMS.",
    }
