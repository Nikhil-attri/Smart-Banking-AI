"""WebSocket connection manager for real-time alerts."""
import json
from typing import Any

from fastapi import WebSocket


class ConnectionManager:
    def __init__(self):
        self.employee_connections: list[WebSocket] = []
        self.customer_connections: dict[int, list[WebSocket]] = {}

    async def connect_employee(self, websocket: WebSocket):
        await websocket.accept()
        self.employee_connections.append(websocket)

    def disconnect_employee(self, websocket: WebSocket):
        if websocket in self.employee_connections:
            self.employee_connections.remove(websocket)

    async def connect_customer(self, user_id: int, websocket: WebSocket):
        await websocket.accept()
        self.customer_connections.setdefault(user_id, []).append(websocket)

    def disconnect_customer(self, user_id: int, websocket: WebSocket):
        conns = self.customer_connections.get(user_id, [])
        if websocket in conns:
            conns.remove(websocket)

    async def broadcast_employees(self, message: dict[str, Any]):
        dead = []
        for ws in self.employee_connections:
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect_employee(ws)

    async def send_customer(self, user_id: int, message: dict[str, Any]):
        for ws in self.customer_connections.get(user_id, []):
            try:
                await ws.send_json(message)
            except Exception:
                pass


manager = ConnectionManager()
