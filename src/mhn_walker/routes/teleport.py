from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

router = APIRouter()


class TeleportRequest(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


@router.post("/teleport")
async def teleport(req: TeleportRequest, request: Request):
    mode_mgr = request.app.state.mode_mgr
    engine = request.app.state.teleport
    await mode_mgr.switch(engine, "teleport", lat=req.lat, lng=req.lng)
    return {"status": "ok", "lat": req.lat, "lng": req.lng}
