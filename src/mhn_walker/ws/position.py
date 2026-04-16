# src/mhn_walker/ws/position.py
import json
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)

ws_router = APIRouter()


class PositionBroadcaster:
    def __init__(self):
        self._clients: set[WebSocket] = set()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self._clients.add(ws)

    def disconnect(self, ws: WebSocket) -> None:
        self._clients.discard(ws)

    async def broadcast(self, lat: float, lng: float) -> None:
        dead: set[WebSocket] = set()
        msg = {"type": "position", "lat": lat, "lng": lng}
        for ws in self._clients:
            try:
                await ws.send_json(msg)
            except Exception:
                dead.add(ws)
        self._clients -= dead

    async def send_event(self, event: dict) -> None:
        dead: set[WebSocket] = set()
        for ws in self._clients:
            try:
                await ws.send_json(event)
            except Exception:
                dead.add(ws)
        self._clients -= dead


@ws_router.websocket("/ws/position")
async def ws_position_endpoint(ws: WebSocket):
    broadcaster: PositionBroadcaster = ws.app.state.broadcaster
    await broadcaster.connect(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        broadcaster.disconnect(ws)


@ws_router.websocket("/ws/joystick")
async def ws_joystick_endpoint(ws: WebSocket):
    await ws.accept()
    joystick_engine = ws.app.state.joystick
    try:
        while True:
            data = json.loads(await ws.receive_text())
            joystick_engine.update(
                heading=data.get("heading"),
                speed_step=data.get("speed_step"),
                moving=data.get("moving"),
            )
    except WebSocketDisconnect:
        pass
