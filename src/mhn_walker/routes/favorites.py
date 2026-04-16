from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

router = APIRouter()


class AddLocationRequest(BaseModel):
    name: str
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class AddRouteRequest(BaseModel):
    name: str
    mode: str
    waypoints: list[list[float]] = Field(min_length=2)


@router.get("/favorites/locations")
async def list_locations(request: Request):
    dao = request.app.state.favorites
    locs = await dao.list_locations()
    return [
        {"id": l.id, "name": l.name, "lat": l.lat, "lng": l.lng}
        for l in locs
    ]


@router.post("/favorites/locations")
async def add_location(req: AddLocationRequest, request: Request):
    dao = request.app.state.favorites
    loc_id = await dao.add_location(req.name, req.lat, req.lng)
    return {"id": loc_id}


@router.delete("/favorites/locations/{location_id}")
async def delete_location(location_id: int, request: Request):
    dao = request.app.state.favorites
    deleted = await dao.delete_location(location_id)
    return {"deleted": deleted}


@router.get("/favorites/routes")
async def list_routes(request: Request):
    dao = request.app.state.favorites
    routes = await dao.list_routes()
    return [
        {"id": r.id, "name": r.name, "mode": r.mode, "waypoints": r.waypoints}
        for r in routes
    ]


@router.post("/favorites/routes")
async def add_route(req: AddRouteRequest, request: Request):
    dao = request.app.state.favorites
    waypoints = [(w[0], w[1]) for w in req.waypoints]
    route_id = await dao.add_route(req.name, req.mode, waypoints)
    return {"id": route_id}


@router.delete("/favorites/routes/{route_id}")
async def delete_route(route_id: int, request: Request):
    dao = request.app.state.favorites
    deleted = await dao.delete_route(route_id)
    return {"deleted": deleted}
