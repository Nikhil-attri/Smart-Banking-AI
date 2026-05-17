from pydantic import BaseModel, EmailStr


class UserSignup(BaseModel):
    email: EmailStr
    phone: str
    password: str
    full_name: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str
    device_id: str | None = None
    device_name: str | None = None
    ip_address: str | None = None
    location: str | None = None


class OtpVerify(BaseModel):
    email: EmailStr
    code: str
    purpose: str = "login"


class BiometricLogin(BaseModel):
    email: EmailStr
    biometric_type: str  # face, fingerprint, voice
    biometric_token: str
    device_id: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict
    risk_assessment: dict | None = None
    requires_otp: bool = False


class PasswordReset(BaseModel):
    email: EmailStr
    new_password: str
    otp_code: str
