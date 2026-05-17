from sqlalchemy.orm import Session

from app.models.user import User
from app.services.chatbot_engine import generate_response, persist_exchange


def handle_chat_message(
    db: Session,
    user_id: int,
    message: str,
    language: str = "en",
    session_id: int | None = None,
) -> dict:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise ValueError("User not found")
    payload = generate_response(db, user, message, language, session_id)
    sid = persist_exchange(db, user_id, message, payload, session_id)
    payload["session_id"] = sid
    return payload
