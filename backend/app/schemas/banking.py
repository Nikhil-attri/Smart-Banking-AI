from pydantic import BaseModel
from datetime import datetime


class ChatRequest(BaseModel):
    message: str
    language: str = "en"
    voice: bool = False


class ChatResponse(BaseModel):
    response: str
    intent: str
    confidence: float
    sentiment: dict
    data: dict = {}


class ChatStreamDone(BaseModel):
    content: str
    intent: str
    cards: list = []
    suggestions: list = []
    session_id: int | None = None


class TransactionCreate(BaseModel):
    account_id: int
    amount: float
    txn_type: str
    merchant: str | None = None
    description: str | None = None
    device_id: str | None = None
    location: str | None = None
    is_foreign: bool = False


class FraudCheckRequest(BaseModel):
    amount: float
    device_mismatch: bool = False
    is_foreign: bool = False
    velocity_24h: int = 1


class FormGuidanceRequest(BaseModel):
    form_type: str | None = None
    field_name: str | None = None
    language: str = "en"


class VoiceRequest(BaseModel):
    text: str
    language: str = "en"
    action: str = "synthesize"  # synthesize | transcribe
