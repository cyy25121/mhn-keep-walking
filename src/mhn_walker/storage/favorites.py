import json
from dataclasses import dataclass
import aiosqlite

@dataclass
class FavoriteLocation:
    id: int | None
    name: str
    lat: float
    lng: float
    created_at: str | None = None

@dataclass
class FavoriteRoute:
    id: int | None
    name: str
    mode: str
    waypoints: list[tuple[float, float]]
    created_at: str | None = None

class FavoritesDAO:
    def __init__(self, db: aiosqlite.Connection):
        self._db = db

    async def add_location(self, name: str, lat: float, lng: float) -> int:
        cursor = await self._db.execute(
            "INSERT INTO favorite_locations (name, lat, lng) VALUES (?, ?, ?)",
            (name, lat, lng),
        )
        await self._db.commit()
        return cursor.lastrowid

    async def list_locations(self) -> list[FavoriteLocation]:
        cursor = await self._db.execute(
            "SELECT id, name, lat, lng, created_at FROM favorite_locations ORDER BY created_at DESC, id DESC"
        )
        rows = await cursor.fetchall()
        return [FavoriteLocation(id=r[0], name=r[1], lat=r[2], lng=r[3], created_at=r[4]) for r in rows]

    async def delete_location(self, location_id: int) -> bool:
        cursor = await self._db.execute("DELETE FROM favorite_locations WHERE id = ?", (location_id,))
        await self._db.commit()
        return cursor.rowcount > 0

    async def add_route(self, name: str, mode: str, waypoints: list[tuple[float, float]]) -> int:
        cursor = await self._db.execute(
            "INSERT INTO favorite_routes (name, mode, waypoints_json) VALUES (?, ?, ?)",
            (name, mode, json.dumps(waypoints)),
        )
        await self._db.commit()
        return cursor.lastrowid

    async def list_routes(self) -> list[FavoriteRoute]:
        cursor = await self._db.execute(
            "SELECT id, name, mode, waypoints_json, created_at FROM favorite_routes ORDER BY created_at DESC"
        )
        rows = await cursor.fetchall()
        return [
            FavoriteRoute(id=r[0], name=r[1], mode=r[2], waypoints=[tuple(p) for p in json.loads(r[3])], created_at=r[4])
            for r in rows
        ]

    async def delete_route(self, route_id: int) -> bool:
        cursor = await self._db.execute("DELETE FROM favorite_routes WHERE id = ?", (route_id,))
        await self._db.commit()
        return cursor.rowcount > 0
