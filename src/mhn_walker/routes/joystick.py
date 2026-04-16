from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

router = APIRouter()


class JoystickStartRequest(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


@router.post("/joystick/start")
async def joystick_start(req: JoystickStartRequest, request: Request):
    mode_mgr = request.app.state.mode_mgr
    engine = request.app.state.joystick
    await mode_mgr.switch(engine, "joystick", lat=req.lat, lng=req.lng)
    return {"status": "started", "lat": req.lat, "lng": req.lng}


@router.post("/joystick/stop")
async def joystick_stop(request: Request):
    mode_mgr = request.app.state.mode_mgr
    await mode_mgr.stop()
    return {"status": "stopped"}
