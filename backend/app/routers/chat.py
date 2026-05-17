import json

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, Query
from typing import Optional
from jose import JWTError
from sqlalchemy.orm import Session

from app.database import get_db, SessionLocal
from app.models.user import User
from app.models.chat import ChatSession, ChatMessage
from app.security import get_current_user, decode_token
from app.services.chatbot_engine import generate_response, stream_tokens, persist_exchange
from app.schemas.banking import ChatRequest, ChatResponse

router = APIRouter(prefix="/api/chat", tags=["Real-time Chat"])


@router.post("", response_model=ChatResponse)
def chat_rest(
    req: ChatRequest,
    session_id: Optional[int] = Query(None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    payload = generate_response(db, user, req.message, req.language, session_id)
    sid = persist_exchange(db, user.id, req.message, payload, session_id)
    payload["session_id"] = sid
    return ChatResponse(
        response=payload["response"],
        intent=payload["intent"],
        confidence=payload["confidence"],
        sentiment=payload["sentiment"],
        data={**payload.get("data", {}), "cards": payload.get("cards"), "suggestions": payload.get("suggestions"), "session_id": sid},
    )


@router.get("/history")
def chat_history(
    session_id: int | None = None,
    limit: int = 50,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if session_id:
        session = db.query(ChatSession).filter(ChatSession.id == session_id, ChatSession.user_id == user.id).first()
        if not session:
            return {"messages": [], "session_id": None}
        msgs = (
            db.query(ChatMessage)
            .filter(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at)
            .limit(limit)
            .all()
        )
    else:
        session = db.query(ChatSession).filter(ChatSession.user_id == user.id).order_by(ChatSession.updated_at.desc()).first()
        if not session:
            return {"messages": [], "session_id": None}
        msgs = db.query(ChatMessage).filter(ChatMessage.session_id == session.id).order_by(ChatMessage.created_at).limit(limit).all()
        session_id = session.id

    return {
        "session_id": session_id,
        "messages": [
            {
                "role": m.role,
                "content": m.content,
                "intent": m.intent,
                "meta": json.loads(m.meta_json) if m.meta_json else None,
                "at": m.created_at.isoformat(),
            }
            for m in msgs
        ],
    }


@router.get("/sessions")
def list_sessions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sessions = db.query(ChatSession).filter(ChatSession.user_id == user.id).order_by(ChatSession.updated_at.desc()).limit(20).all()
    return [{"id": s.id, "title": s.title, "updated_at": s.updated_at.isoformat()} for s in sessions]


@router.websocket("/ws")
async def chat_websocket(websocket: WebSocket, token: str = Query(...)):
    try:
        payload = decode_token(token)
        user_id = int(payload["sub"])
    except (JWTError, KeyError, TypeError, ValueError):
        await websocket.close(code=4001)
        return

    await websocket.accept()
    await websocket.send_json({"type": "connected", "message": "Aria is online. Ask me anything about your banking."})

    try:
        while True:
            raw = await websocket.receive_text()
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                data = {"message": raw, "language": "en"}

            message = (data.get("message") or "").strip()
            if not message:
                continue
            if message == "ping":
                await websocket.send_json({"type": "pong"})
                continue

            language = data.get("language", "en")
            session_id = data.get("session_id")

            await websocket.send_json({"type": "typing", "active": True})

            db = SessionLocal()
            try:
                user = db.query(User).filter(User.id == user_id).first()
                if not user:
                    await websocket.send_json({"type": "error", "message": "User not found"})
                    continue

                result = generate_response(db, user, message, language, session_id)
                sid = persist_exchange(db, user.id, message, result, session_id)

                await websocket.send_json({
                    "type": "start",
                    "intent": result["intent"],
                    "confidence": result["confidence"],
                    "session_id": sid,
                })

                accumulated = ""
                async for chunk in stream_tokens(result["response"]):
                    accumulated += chunk
                    await websocket.send_json({"type": "token", "content": chunk})

                await websocket.send_json({
                    "type": "done",
                    "content": result["response"],
                    "intent": result["intent"],
                    "sentiment": result["sentiment"],
                    "cards": result.get("cards", []),
                    "suggestions": result.get("suggestions", []),
                    "session_id": sid,
                })
            finally:
                db.close()
                await websocket.send_json({"type": "typing", "active": False})

    except WebSocketDisconnect:
        pass
