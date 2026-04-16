import math
from dataclasses import dataclass
import httpx

@dataclass
class ResolvedRoute:
    points: list[tuple[float, float]]
    distance_m: float
    duration_s: float
    snapped: bool

class OSRMClient:
    def __init__(self, base_url: str = "https://router.project-osrm.org"):
        self._base_url = base_url.rstrip("/")
        self._http = httpx.AsyncClient(timeout=10.0)

    async def resolve(self, waypoints: list[tuple[float, float]], snap: bool) -> ResolvedRoute:
        if len(waypoints) < 2:
            return ResolvedRoute(points=list(waypoints), distance_m=0.0, duration_s=0.0, snapped=False)
        if not snap:
            return self._as_polyline(waypoints)
        try:
            return await self._snap_to_road(waypoints)
        except (httpx.HTTPError, KeyError, ValueError):
            return self._as_polyline(waypoints)

    async def _snap_to_road(self, waypoints: list[tuple[float, float]]) -> ResolvedRoute:
        coords = ";".join(f"{lng},{lat}" for lat, lng in waypoints)
        url = f"{self._base_url}/route/v1/foot/{coords}"
        resp = await self._http.get(url, params={"overview": "full", "geometries": "geojson"})
        resp.raise_for_status()
        data = resp.json()
        if data.get("code") != "Ok":
            raise ValueError(f"OSRM error: {data.get('code')}")
        route = data["routes"][0]
        coords_list = route["geometry"]["coordinates"]
        points = [(c[1], c[0]) for c in coords_list]
        return ResolvedRoute(points=points, distance_m=route["distance"], duration_s=route["duration"], snapped=True)

    @staticmethod
    def _as_polyline(waypoints: list[tuple[float, float]]) -> ResolvedRoute:
        total = 0.0
        for i in range(1, len(waypoints)):
            total += _haversine(*waypoints[i - 1], *waypoints[i])
        return ResolvedRoute(points=list(waypoints), distance_m=total, duration_s=total / 1.39 if total > 0 else 0.0, snapped=False)

    async def close(self):
        await self._http.aclose()

def _haversine(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlng / 2) ** 2
    return 6_371_000 * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
