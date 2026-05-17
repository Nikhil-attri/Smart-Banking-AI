from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from jose import JWTError

from app.security import decode_token
from app.services.realtime import manager

router = APIRouter(tags=["Realtime"])


@router.websocket("/ws/employee/alerts")
async def employee_alerts_ws(websocket: WebSocket, token: str = Query(...)):
    try:
        payload = decode_token(token)
        role = payload.get("role")
        if role not in ("employee", "admin"):
            await websocket.close(code=4003)
            return
    except JWTError:
        await websocket.close(code=4001)
        return

    await manager.connect_employee(websocket)
    try:
        await websocket.send_json({"type": "connected", "message": "Real-time fraud & ticket alerts active"})
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        manager.disconnect_employee(websocket)


@router.websocket("/ws/customer/alerts")
async def customer_alerts_ws(websocket: WebSocket, token: str = Query(...)):
    try:
        payload = decode_token(token)
        user_id = int(payload.get("sub"))
    except (JWTError, TypeError, ValueError):
        await websocket.close(code=4001)
        return

    await manager.connect_customer(user_id, websocket)
    try:
        await websocket.send_json({"type": "connected", "message": "Payment & security alerts active"})
        while True:
            if await websocket.receive_text() == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        manager.disconnect_customer(user_id, websocket)
