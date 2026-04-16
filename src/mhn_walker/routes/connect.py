from fastapi import APIRouter, Request
from pydantic import BaseModel

router = APIRouter()


class ConnectRequest(BaseModel):
    password: str


@router.post("/connect")
async def connect(req: ConnectRequest, request: Request):
    tunnel = request.app.state.tunnel
    device = request.app.state.device
    info = await tunnel.start(req.password)
    await device.connect(info)
    await request.app.state.broadcaster.send_event(
        {"type": "status", "tunnel": "running", "device": True}
    )
    return {"status": "connected", "tunnel": info}


@router.post("/disconnect")
async def disconnect(request: Request):
    mode_mgr = request.app.state.mode_mgr
    device = request.app.state.device
    tunnel = request.app.state.tunnel
    await mode_mgr.stop()
    await device.disconnect()
    await tunnel.stop()
    await request.app.state.broadcaster.send_event(
        {"type": "status", "tunnel": "stopped", "device": False}
    )
    return {"status": "disconnected"}


@router.get("/status")
async def status(request: Request):
    tunnel = request.app.state.tunnel
    device = request.app.state.device
    mode_mgr = request.app.state.mode_mgr
    return {
        "tunnel": tunnel.state.value,
        "device": device.connected,
        "mode": mode_mgr.current_mode,
    }
