from pydantic import BaseModel
from datetime import datetime


class ComplaintCreate(BaseModel):
    title: str
    description: str


class ComplaintResponse(BaseModel):
    id: int
    title: str
    category: str | None
    urgency: str
    status: str
    department: str | None
    ai_suggestion: str | None
    created_at: datetime

    class Config:
        from_attributes = True


class TicketUpdate(BaseModel):
    status: str | None = None
    resolution_notes: str | None = None
    assigned_to: int | None = None
