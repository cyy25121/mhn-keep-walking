from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

router = APIRouter()

SPEED_MAP = {"walk": 5.0, "run": 10.0, "bike": 20.0}


class WalkStartRequest(BaseModel):
    waypoints: list[list[float]] = Field(min_length=2)
    snap: bool = False
    speed: str = "walk"


@router.post("/walk/start")
async def walk_start(req: WalkStartRequest, request: Request):
    osrm = request.app.state.osrm
    mode_mgr = request.app.state.mode_mgr
    engine = request.app.state.walk

    waypoints = [(w[0], w[1]) for w in req.waypoints]
    route = await osrm.resolve(waypoints, snap=req.snap)
    speed_kmh = SPEED_MAP.get(req.speed, 5.0)

    await mode_mgr.switch(engine, "walk", points=route.points, speed_kmh=speed_kmh)
    return {
        "status": "started",
        "snapped": route.snapped,
        "distance_m": route.distance_m,
        "duration_s": route.duration_s,
        "points_count": len(route.points),
    }


@router.post("/walk/pause")
async def walk_pause(request: Request):
    engine = request.app.state.walk
    await engine.pause()
    return {"status": "paused"}


@router.post("/walk/resume")
async def walk_resume(request: Request):
    engine = request.app.state.walk
    await engine.resume()
    return {"status": "resumed"}


@router.post("/walk/stop")
async def walk_stop(request: Request):
    mode_mgr = request.app.state.mode_mgr
    await mode_mgr.stop()
    return {"status": "stopped"}
