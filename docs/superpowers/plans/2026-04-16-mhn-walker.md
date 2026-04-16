# MHN Walker Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a local web app (FastAPI + Leaflet) that simulates GPS on iOS 17+ via pymobiledevice3, with Teleport / Walk / Joystick modes, OSRM routing, jitter, and SQLite favorites.

**Architecture:** Python backend (FastAPI + uvicorn) communicates with the iPhone through pymobiledevice3's Python API over a sudo-managed lockdown tunnel. Three simulator engines produce coordinate sequences; a WebSocket pushes live position to a Leaflet map in the browser. Right-sidebar layout with mode tabs, speed controls, and favorites.

**Tech Stack:** Python 3.11+, FastAPI, uvicorn, pymobiledevice3, httpx, aiosqlite, Leaflet, OpenStreetMap, OSRM.

**Spec:** `docs/superpowers/specs/2026-04-16-mhn-walker-design.md`

---

## File Structure

```
mhn-walker/
├── pyproject.toml
├── README.md
├── src/mhn_walker/
│   ├── __init__.py
│   ├── __main__.py
│   ├── app.py
│   ├── config.py
│   ├── tunnel/
│   │   ├── __init__.py
│   │   └── supervisor.py
│   ├── device/
│   │   ├── __init__.py
│   │   ├── client.py
│   │   └── reconnect.py
│   ├── simulator/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── jitter.py
│   │   ├── teleport.py
│   │   ├── walk.py
│   │   ├── joystick.py
│   │   └── mode_manager.py
│   ├── routing/
│   │   ├── __init__.py
│   │   └── osrm.py
│   ├── storage/
│   │   ├── __init__.py
│   │   ├── db.py
│   │   └── favorites.py
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── connect.py
│   │   ├── teleport.py
│   │   ├── walk.py
│   │   ├── joystick.py
│   │   └── favorites.py
│   └── ws/
│       ├── __init__.py
│       └── position.py
├── web/
│   ├── index.html
│   ├── app.js
│   └── style.css
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── unit/
│   │   ├── __init__.py
│   │   ├── test_jitter.py
│   │   ├── test_storage.py
│   │   ├── test_osrm.py
│   │   ├── test_teleport.py
│   │   ├── test_walk.py
│   │   ├── test_joystick.py
│   │   ├── test_mode_manager.py
│   │   ├── test_tunnel.py
│   │   └── test_device.py
│   └── integration/
│       ├── __init__.py
│       └── test_routes.py
└── docs/
    ├── manual-smoke.md
    └── superpowers/
```

---

### Task 1: Project Scaffold

**Files:**
- Create: `pyproject.toml`
- Create: `src/mhn_walker/__init__.py`
- Create: `src/mhn_walker/__main__.py`
- Create: `src/mhn_walker/config.py`
- Create: `src/mhn_walker/app.py` (skeleton)
- Create: all `__init__.py` for subpackages
- Create: `tests/__init__.py`, `tests/conftest.py`
- Create: `tests/unit/__init__.py`, `tests/integration/__init__.py`

- [ ] **Step 1: Create pyproject.toml**

```toml
[project]
name = "mhn-walker"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "fastapi>=0.110",
    "uvicorn[standard]>=0.27",
    "pymobiledevice3>=4.0",
    "httpx>=0.27",
    "aiosqlite>=0.20",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "pytest-asyncio>=0.23",
    "respx>=0.21",
    "coverage>=7.4",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/mhn_walker"]

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```

- [ ] **Step 2: Create config.py**

```python
# src/mhn_walker/config.py
from dataclasses import dataclass


@dataclass
class Config:
    host: str = "127.0.0.1"
    port: int = 8080
    osrm_url: str = "https://router.project-osrm.org"
    db_path: str = "mhn_walker.sqlite"
    speed_walk_kmh: float = 5.0
    speed_run_kmh: float = 10.0
    speed_bike_kmh: float = 20.0
    max_speed_kmh: float = 50.0
    jitter_meters: float = 2.0
    jitter_speed_pct: float = 0.10
    walk_tick_hz: float = 1.0
    joystick_tick_hz: float = 10.0
    tunnel_health_interval: float = 5.0
    tunnel_max_retries: int = 1
    dvt_max_retries: int = 3
```

- [ ] **Step 3: Create __main__.py**

```python
# src/mhn_walker/__main__.py
import uvicorn
from mhn_walker.config import Config


def main():
    cfg = Config()
    uvicorn.run("mhn_walker.app:create_app", factory=True, host=cfg.host, port=cfg.port)


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Create app.py skeleton**

```python
# src/mhn_walker/app.py
from contextlib import asynccontextmanager
from fastapi import FastAPI


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="MHN Walker", lifespan=lifespan)
    return app
```

- [ ] **Step 5: Create all __init__.py files and tests structure**

Create empty `__init__.py` in each of these directories:

```
src/mhn_walker/__init__.py
src/mhn_walker/tunnel/__init__.py
src/mhn_walker/device/__init__.py
src/mhn_walker/simulator/__init__.py
src/mhn_walker/routing/__init__.py
src/mhn_walker/storage/__init__.py
src/mhn_walker/routes/__init__.py
src/mhn_walker/ws/__init__.py
tests/__init__.py
tests/unit/__init__.py
tests/integration/__init__.py
```

- [ ] **Step 6: Create tests/conftest.py**

```python
# tests/conftest.py
from dataclasses import dataclass


@dataclass
class FakeDeviceClient:
    """Spy that records set_location calls."""
    calls: list = None
    should_fail: bool = False
    fail_count: int = 0

    def __post_init__(self):
        if self.calls is None:
            self.calls = []

    async def set_location(self, lat: float, lng: float) -> None:
        if self.should_fail:
            self.fail_count += 1
            raise ConnectionError("DVT session lost")
        self.calls.append((lat, lng))

    async def clear_location(self) -> None:
        self.calls.append("clear")
```

- [ ] **Step 7: Install and verify**

Run: `pip install -e ".[dev]"`
Expected: installs successfully.

Run: `python -c "from mhn_walker.config import Config; print(Config())"`
Expected: prints Config with all defaults.

- [ ] **Step 8: Commit**

```bash
git add pyproject.toml src/ tests/
git commit -m "feat: project scaffold with config, entrypoint, and test structure"
```

---

### Task 2: Jitter Module

**Files:**
- Create: `src/mhn_walker/simulator/jitter.py`
- Create: `tests/unit/test_jitter.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/unit/test_jitter.py
import math

from mhn_walker.simulator.jitter import apply_position_jitter, apply_speed_jitter


def test_position_jitter_within_bounds():
    lat, lng = 25.0330, 121.5654
    max_m = 3.0
    for _ in range(1000):
        jlat, jlng = apply_position_jitter(lat, lng, max_m)
        dlat_m = abs(jlat - lat) * 111_320
        dlng_m = abs(jlng - lng) * 111_320 * math.cos(math.radians(lat))
        dist = math.sqrt(dlat_m**2 + dlng_m**2)
        assert dist <= max_m + 0.01


def test_position_jitter_has_variance():
    lat, lng = 25.0330, 121.5654
    samples = [apply_position_jitter(lat, lng, 3.0) for _ in range(100)]
    lats = [s[0] for s in samples]
    assert max(lats) - min(lats) > 0


def test_position_jitter_zero_max_returns_original():
    lat, lng = 25.0330, 121.5654
    jlat, jlng = apply_position_jitter(lat, lng, 0.0)
    assert jlat == lat
    assert jlng == lng


def test_speed_jitter_within_bounds():
    speed = 5.0
    pct = 0.10
    for _ in range(1000):
        s = apply_speed_jitter(speed, pct)
        assert speed * (1 - pct) - 0.01 <= s <= speed * (1 + pct) + 0.01


def test_speed_jitter_mean_near_original():
    speed = 10.0
    samples = [apply_speed_jitter(speed, 0.10) for _ in range(1000)]
    mean = sum(samples) / len(samples)
    assert abs(mean - speed) < 0.5
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/unit/test_jitter.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'mhn_walker.simulator.jitter'`

- [ ] **Step 3: Write the implementation**

```python
# src/mhn_walker/simulator/jitter.py
import math
import random


def apply_position_jitter(lat: float, lng: float, max_meters: float) -> tuple[float, float]:
    if max_meters <= 0:
        return lat, lng
    angle = random.uniform(0, 2 * math.pi)
    distance = random.uniform(0, max_meters)
    dlat = distance * math.cos(angle) / 111_320
    dlng = distance * math.sin(angle) / (111_320 * math.cos(math.radians(lat)))
    return lat + dlat, lng + dlng


def apply_speed_jitter(speed_kmh: float, pct: float) -> float:
    factor = 1.0 + random.uniform(-pct, pct)
    return speed_kmh * factor
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/unit/test_jitter.py -v`
Expected: 5 passed.

- [ ] **Step 5: Commit**

```bash
git add src/mhn_walker/simulator/jitter.py tests/unit/test_jitter.py
git commit -m "feat: jitter module with position and speed noise"
```

---

### Task 3: Storage Module

**Files:**
- Create: `src/mhn_walker/storage/db.py`
- Create: `src/mhn_walker/storage/favorites.py`
- Create: `tests/unit/test_storage.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/unit/test_storage.py
import pytest
from mhn_walker.storage.db import init_db
from mhn_walker.storage.favorites import FavoritesDAO


@pytest.fixture
async def dao():
    db = await init_db(":memory:")
    yield FavoritesDAO(db)
    await db.close()


async def test_add_and_list_locations(dao):
    loc_id = await dao.add_location("Home", 25.033, 121.565)
    assert loc_id is not None
    locs = await dao.list_locations()
    assert len(locs) == 1
    assert locs[0].name == "Home"
    assert locs[0].lat == 25.033
    assert locs[0].lng == 121.565


async def test_delete_location(dao):
    loc_id = await dao.add_location("Office", 25.040, 121.570)
    deleted = await dao.delete_location(loc_id)
    assert deleted is True
    assert await dao.list_locations() == []


async def test_delete_nonexistent_location(dao):
    deleted = await dao.delete_location(9999)
    assert deleted is False


async def test_add_and_list_routes(dao):
    wps = [(25.033, 121.565), (25.040, 121.570)]
    route_id = await dao.add_route("Egg Loop", "snap", wps)
    assert route_id is not None
    routes = await dao.list_routes()
    assert len(routes) == 1
    assert routes[0].name == "Egg Loop"
    assert routes[0].mode == "snap"
    assert routes[0].waypoints == wps


async def test_delete_route(dao):
    wps = [(25.033, 121.565), (25.040, 121.570)]
    route_id = await dao.add_route("Loop", "polyline", wps)
    deleted = await dao.delete_route(route_id)
    assert deleted is True
    assert await dao.list_routes() == []


async def test_locations_ordered_newest_first(dao):
    await dao.add_location("A", 1.0, 1.0)
    await dao.add_location("B", 2.0, 2.0)
    locs = await dao.list_locations()
    assert locs[0].name == "B"
    assert locs[1].name == "A"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/unit/test_storage.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write db.py**

```python
# src/mhn_walker/storage/db.py
import aiosqlite

SCHEMA = """\
CREATE TABLE IF NOT EXISTS favorite_locations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    lat REAL NOT NULL,
    lng REAL NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS favorite_routes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    mode TEXT NOT NULL,
    waypoints_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


async def init_db(db_path: str) -> aiosqlite.Connection:
    db = await aiosqlite.connect(db_path)
    await db.executescript(SCHEMA)
    await db.commit()
    return db
```

- [ ] **Step 4: Write favorites.py**

```python
# src/mhn_walker/storage/favorites.py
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
            "SELECT id, name, lat, lng, created_at FROM favorite_locations ORDER BY created_at DESC"
        )
        rows = await cursor.fetchall()
        return [
            FavoriteLocation(id=r[0], name=r[1], lat=r[2], lng=r[3], created_at=r[4])
            for r in rows
        ]

    async def delete_location(self, location_id: int) -> bool:
        cursor = await self._db.execute(
            "DELETE FROM favorite_locations WHERE id = ?", (location_id,)
        )
        await self._db.commit()
        return cursor.rowcount > 0

    async def add_route(
        self, name: str, mode: str, waypoints: list[tuple[float, float]]
    ) -> int:
        cursor = await self._db.execute(
            "INSERT INTO favorite_routes (name, mode, waypoints_json) VALUES (?, ?, ?)",
            (name, mode, json.dumps(waypoints)),
        )
        await self._db.commit()
        return cursor.lastrowid

    async def list_routes(self) -> list[FavoriteRoute]:
        cursor = await self._db.execute(
            "SELECT id, name, mode, waypoints_json, created_at "
            "FROM favorite_routes ORDER BY created_at DESC"
        )
        rows = await cursor.fetchall()
        return [
            FavoriteRoute(
                id=r[0], name=r[1], mode=r[2],
                waypoints=[tuple(p) for p in json.loads(r[3])],
                created_at=r[4],
            )
            for r in rows
        ]

    async def delete_route(self, route_id: int) -> bool:
        cursor = await self._db.execute(
            "DELETE FROM favorite_routes WHERE id = ?", (route_id,)
        )
        await self._db.commit()
        return cursor.rowcount > 0
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `pytest tests/unit/test_storage.py -v`
Expected: 7 passed.

- [ ] **Step 6: Commit**

```bash
git add src/mhn_walker/storage/ tests/unit/test_storage.py
git commit -m "feat: SQLite storage with favorites DAO for locations and routes"
```

---

### Task 4: OSRM Routing Client

**Files:**
- Create: `src/mhn_walker/routing/osrm.py`
- Create: `tests/unit/test_osrm.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/unit/test_osrm.py
import math
import pytest
import httpx
import respx

from mhn_walker.routing.osrm import OSRMClient


@pytest.fixture
def client():
    return OSRMClient("https://router.project-osrm.org")


SAMPLE_OSRM_RESPONSE = {
    "code": "Ok",
    "routes": [
        {
            "geometry": {
                "coordinates": [
                    [121.565, 25.033],
                    [121.566, 25.034],
                    [121.570, 25.040],
                ]
            },
            "distance": 850.5,
            "duration": 612.0,
        }
    ],
}


@respx.mock
async def test_snap_to_road_success(client):
    respx.get("https://router.project-osrm.org/route/v1/foot/121.565,25.033;121.57,25.04").mock(
        return_value=httpx.Response(200, json=SAMPLE_OSRM_RESPONSE)
    )
    result = await client.resolve([(25.033, 121.565), (25.040, 121.570)], snap=True)
    assert result.snapped is True
    assert result.distance_m == 850.5
    assert result.duration_s == 612.0
    assert result.points[0] == (25.033, 121.565)
    assert result.points[-1] == (25.040, 121.570)


@respx.mock
async def test_snap_fallback_on_http_error(client):
    respx.get(url__startswith="https://router.project-osrm.org/route/").mock(
        return_value=httpx.Response(500)
    )
    result = await client.resolve([(25.033, 121.565), (25.040, 121.570)], snap=True)
    assert result.snapped is False
    assert len(result.points) == 2


async def test_polyline_mode_no_http(client):
    result = await client.resolve([(25.033, 121.565), (25.040, 121.570)], snap=False)
    assert result.snapped is False
    assert result.points == [(25.033, 121.565), (25.040, 121.570)]
    assert result.distance_m > 0


async def test_single_point(client):
    result = await client.resolve([(25.033, 121.565)], snap=True)
    assert result.points == [(25.033, 121.565)]
    assert result.distance_m == 0.0
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/unit/test_osrm.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write the implementation**

```python
# src/mhn_walker/routing/osrm.py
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

    async def resolve(
        self, waypoints: list[tuple[float, float]], snap: bool
    ) -> ResolvedRoute:
        if len(waypoints) < 2:
            return ResolvedRoute(
                points=list(waypoints), distance_m=0.0, duration_s=0.0, snapped=False
            )
        if not snap:
            return self._as_polyline(waypoints)
        try:
            return await self._snap_to_road(waypoints)
        except (httpx.HTTPError, KeyError, ValueError):
            return self._as_polyline(waypoints)

    async def _snap_to_road(
        self, waypoints: list[tuple[float, float]]
    ) -> ResolvedRoute:
        coords = ";".join(f"{lng},{lat}" for lat, lng in waypoints)
        url = f"{self._base_url}/route/v1/foot/{coords}"
        resp = await self._http.get(
            url, params={"overview": "full", "geometries": "geojson"}
        )
        resp.raise_for_status()
        data = resp.json()
        if data.get("code") != "Ok":
            raise ValueError(f"OSRM error: {data.get('code')}")
        route = data["routes"][0]
        coords_list = route["geometry"]["coordinates"]
        points = [(c[1], c[0]) for c in coords_list]
        return ResolvedRoute(
            points=points,
            distance_m=route["distance"],
            duration_s=route["duration"],
            snapped=True,
        )

    @staticmethod
    def _as_polyline(waypoints: list[tuple[float, float]]) -> ResolvedRoute:
        total = 0.0
        for i in range(1, len(waypoints)):
            total += _haversine(*waypoints[i - 1], *waypoints[i])
        return ResolvedRoute(
            points=list(waypoints),
            distance_m=total,
            duration_s=total / 1.39 if total > 0 else 0.0,
            snapped=False,
        )

    async def close(self):
        await self._http.aclose()


def _haversine(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlng / 2) ** 2
    )
    return 6_371_000 * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/unit/test_osrm.py -v`
Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add src/mhn_walker/routing/ tests/unit/test_osrm.py
git commit -m "feat: OSRM routing client with snap-to-road and polyline fallback"
```

---

### Task 5: Simulator Base + Teleport Engine

**Files:**
- Create: `src/mhn_walker/simulator/base.py`
- Create: `src/mhn_walker/simulator/teleport.py`
- Create: `tests/unit/test_teleport.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/unit/test_teleport.py
import pytest
from tests.conftest import FakeDeviceClient
from mhn_walker.simulator.teleport import TeleportEngine


@pytest.fixture
def device():
    return FakeDeviceClient()


@pytest.fixture
def positions():
    return []


@pytest.fixture
def engine(device, positions):
    async def on_pos(lat, lng):
        positions.append((lat, lng))
    return TeleportEngine(device, on_pos)


async def test_teleport_sets_location(engine, device, positions):
    await engine.start(lat=25.033, lng=121.565)
    assert device.calls == [(25.033, 121.565)]
    assert positions == [(25.033, 121.565)]


async def test_teleport_is_not_running_after(engine):
    await engine.start(lat=25.033, lng=121.565)
    assert engine.is_running is False


async def test_stop_is_safe_when_not_running(engine):
    await engine.stop()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/unit/test_teleport.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write base.py**

```python
# src/mhn_walker/simulator/base.py
from typing import Protocol, runtime_checkable


class PositionCallback(Protocol):
    async def __call__(self, lat: float, lng: float) -> None: ...


@runtime_checkable
class DeviceClientProtocol(Protocol):
    async def set_location(self, lat: float, lng: float) -> None: ...
    async def clear_location(self) -> None: ...


@runtime_checkable
class IEngine(Protocol):
    @property
    def is_running(self) -> bool: ...
    async def start(self, **kwargs) -> None: ...
    async def stop(self) -> None: ...
```

- [ ] **Step 4: Write teleport.py**

```python
# src/mhn_walker/simulator/teleport.py
from typing import Callable, Awaitable


class TeleportEngine:
    def __init__(self, device, on_position: Callable[..., Awaitable]):
        self._device = device
        self._on_position = on_position
        self._running = False

    @property
    def is_running(self) -> bool:
        return self._running

    async def start(self, *, lat: float, lng: float) -> None:
        self._running = True
        try:
            await self._device.set_location(lat, lng)
            await self._on_position(lat, lng)
        finally:
            self._running = False

    async def stop(self) -> None:
        self._running = False
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `pytest tests/unit/test_teleport.py -v`
Expected: 3 passed.

- [ ] **Step 6: Commit**

```bash
git add src/mhn_walker/simulator/base.py src/mhn_walker/simulator/teleport.py tests/unit/test_teleport.py
git commit -m "feat: simulator base protocol and teleport engine"
```

---

### Task 6: Walk Engine

**Files:**
- Create: `src/mhn_walker/simulator/walk.py`
- Create: `tests/unit/test_walk.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/unit/test_walk.py
import asyncio
import math
import pytest
from tests.conftest import FakeDeviceClient
from mhn_walker.simulator.walk import WalkEngine


@pytest.fixture
def device():
    return FakeDeviceClient()


@pytest.fixture
def positions():
    return []


@pytest.fixture
def engine(device, positions):
    async def on_pos(lat, lng):
        positions.append((lat, lng))
    return WalkEngine(
        device, on_pos,
        tick_hz=10.0,
        jitter_meters=0.0,
        jitter_speed_pct=0.0,
    )


async def test_walk_visits_all_points(engine, device):
    points = [(25.033, 121.565), (25.0331, 121.5651)]
    await engine.start(points=points, speed_kmh=50.0)
    await asyncio.sleep(0.5)
    await engine.stop()
    assert len(device.calls) >= 2


async def test_walk_ends_naturally(engine, device, positions):
    points = [(0.0, 0.0), (0.00001, 0.0)]
    await engine.start(points=points, speed_kmh=100.0)
    await asyncio.sleep(1.0)
    assert engine.is_running is False
    assert len(positions) >= 1


async def test_walk_stop_cancels(engine, device):
    points = [(0.0, 0.0), (1.0, 0.0)]
    await engine.start(points=points, speed_kmh=5.0)
    await asyncio.sleep(0.2)
    await engine.stop()
    assert engine.is_running is False


async def test_walk_pause_resume(engine, device):
    points = [(0.0, 0.0), (1.0, 0.0)]
    await engine.start(points=points, speed_kmh=5.0)
    await asyncio.sleep(0.15)
    count_before = len(device.calls)
    await engine.pause()
    await asyncio.sleep(0.3)
    count_during_pause = len(device.calls)
    assert count_during_pause == count_before or count_during_pause == count_before + 1
    await engine.resume()
    await asyncio.sleep(0.15)
    assert len(device.calls) > count_during_pause
    await engine.stop()


async def test_walk_with_jitter():
    device = FakeDeviceClient()
    positions = []

    async def on_pos(lat, lng):
        positions.append((lat, lng))

    engine = WalkEngine(
        device, on_pos,
        tick_hz=10.0,
        jitter_meters=3.0,
        jitter_speed_pct=0.0,
    )
    points = [(25.033, 121.565), (25.034, 121.566)]
    await engine.start(points=points, speed_kmh=50.0)
    await asyncio.sleep(0.5)
    await engine.stop()
    lats = [p[0] for p in positions]
    assert max(lats) != min(lats) if len(lats) > 1 else True
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/unit/test_walk.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write the implementation**

```python
# src/mhn_walker/simulator/walk.py
import asyncio
import math
import random
from typing import Callable, Awaitable

from mhn_walker.simulator.jitter import apply_position_jitter


class WalkEngine:
    def __init__(
        self,
        device,
        on_position: Callable[..., Awaitable],
        tick_hz: float = 1.0,
        jitter_meters: float = 2.0,
        jitter_speed_pct: float = 0.10,
    ):
        self._device = device
        self._on_position = on_position
        self._tick_hz = tick_hz
        self._jitter_m = jitter_meters
        self._jitter_spd = jitter_speed_pct
        self._running = False
        self._paused = False
        self._task: asyncio.Task | None = None

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def is_paused(self) -> bool:
        return self._paused

    async def start(self, *, points: list[tuple[float, float]], speed_kmh: float) -> None:
        if self._running:
            return
        self._running = True
        self._paused = False
        self._task = asyncio.create_task(self._run(points, speed_kmh))

    async def pause(self) -> None:
        self._paused = True

    async def resume(self) -> None:
        self._paused = False

    async def stop(self) -> None:
        self._running = False
        self._paused = False
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self._task = None

    async def _run(self, points: list[tuple[float, float]], speed_kmh: float) -> None:
        tick_interval = 1.0 / self._tick_hz
        speed_ms = speed_kmh * 1000.0 / 3600.0
        step_m = speed_ms * tick_interval
        path = _interpolate(points, step_m)
        try:
            for lat, lng in path:
                if not self._running:
                    break
                while self._paused and self._running:
                    await asyncio.sleep(0.05)
                if not self._running:
                    break
                jlat, jlng = apply_position_jitter(lat, lng, self._jitter_m)
                await self._device.set_location(jlat, jlng)
                await self._on_position(jlat, jlng)
                jittered = tick_interval * (
                    1.0 + random.uniform(-self._jitter_spd, self._jitter_spd)
                )
                await asyncio.sleep(jittered)
        except asyncio.CancelledError:
            pass
        finally:
            self._running = False


def _interpolate(
    points: list[tuple[float, float]], step_m: float
) -> list[tuple[float, float]]:
    if len(points) < 2:
        return list(points)
    result: list[tuple[float, float]] = []
    for i in range(len(points) - 1):
        lat1, lng1 = points[i]
        lat2, lng2 = points[i + 1]
        seg_m = _haversine(lat1, lng1, lat2, lng2)
        steps = max(1, int(seg_m / step_m))
        for s in range(steps):
            t = s / steps
            result.append((lat1 + t * (lat2 - lat1), lng1 + t * (lng2 - lng1)))
    result.append(points[-1])
    return result


def _haversine(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlng / 2) ** 2
    )
    return 6_371_000 * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/unit/test_walk.py -v`
Expected: 5 passed.

- [ ] **Step 5: Commit**

```bash
git add src/mhn_walker/simulator/walk.py tests/unit/test_walk.py
git commit -m "feat: walk engine with interpolation, jitter, pause/resume"
```

---

### Task 7: Joystick Engine

**Files:**
- Create: `src/mhn_walker/simulator/joystick.py`
- Create: `tests/unit/test_joystick.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/unit/test_joystick.py
import asyncio
import pytest
from tests.conftest import FakeDeviceClient
from mhn_walker.simulator.joystick import JoystickEngine, SPEED_STEPS


@pytest.fixture
def device():
    return FakeDeviceClient()


@pytest.fixture
def positions():
    return []


@pytest.fixture
def engine(device, positions):
    async def on_pos(lat, lng):
        positions.append((lat, lng))
    return JoystickEngine(device, on_pos, tick_hz=20.0, jitter_meters=0.0)


async def test_joystick_starts_at_given_position(engine, device):
    await engine.start(lat=25.033, lng=121.565)
    await asyncio.sleep(0.1)
    assert engine.is_running is True
    await engine.stop()


async def test_joystick_moves_north(engine, device, positions):
    await engine.start(lat=0.0, lng=0.0)
    engine.update(heading=0.0, moving=True, speed_step="run")
    await asyncio.sleep(0.3)
    await engine.stop()
    assert len(positions) > 0
    assert positions[-1][0] > 0.0


async def test_joystick_moves_east(engine, device, positions):
    await engine.start(lat=0.0, lng=0.0)
    engine.update(heading=90.0, moving=True, speed_step="walk")
    await asyncio.sleep(0.3)
    await engine.stop()
    assert len(positions) > 0
    assert positions[-1][1] > 0.0


async def test_joystick_no_move_when_not_moving(engine, device, positions):
    await engine.start(lat=25.0, lng=121.0)
    await asyncio.sleep(0.15)
    await engine.stop()
    assert len(positions) == 0


async def test_joystick_speed_step_change(engine, device, positions):
    await engine.start(lat=0.0, lng=0.0)
    engine.update(heading=0.0, moving=True, speed_step="walk")
    await asyncio.sleep(0.2)
    count_walk = len(positions)
    engine.update(speed_step="bike")
    await asyncio.sleep(0.2)
    await engine.stop()
    count_total = len(positions)
    walk_dist = positions[count_walk - 1][0] if count_walk > 0 else 0
    final_dist = positions[-1][0]
    assert final_dist > walk_dist


async def test_speed_steps_constants():
    assert "walk" in SPEED_STEPS
    assert "run" in SPEED_STEPS
    assert "bike" in SPEED_STEPS
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/unit/test_joystick.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write the implementation**

```python
# src/mhn_walker/simulator/joystick.py
import asyncio
import math
from typing import Callable, Awaitable

from mhn_walker.simulator.jitter import apply_position_jitter

SPEED_STEPS: dict[str, float] = {"walk": 5.0, "run": 10.0, "bike": 20.0}


class JoystickEngine:
    def __init__(
        self,
        device,
        on_position: Callable[..., Awaitable],
        tick_hz: float = 10.0,
        jitter_meters: float = 2.0,
    ):
        self._device = device
        self._on_position = on_position
        self._tick_hz = tick_hz
        self._jitter_m = jitter_meters
        self._running = False
        self._task: asyncio.Task | None = None
        self._heading: float = 0.0
        self._speed_step: str = "walk"
        self._moving: bool = False
        self._lat: float = 0.0
        self._lng: float = 0.0

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def position(self) -> tuple[float, float]:
        return self._lat, self._lng

    async def start(self, *, lat: float, lng: float) -> None:
        self._lat = lat
        self._lng = lng
        self._running = True
        self._moving = False
        self._task = asyncio.create_task(self._tick_loop())

    def update(
        self,
        *,
        heading: float | None = None,
        speed_step: str | None = None,
        moving: bool | None = None,
    ) -> None:
        if heading is not None:
            self._heading = heading
        if speed_step is not None and speed_step in SPEED_STEPS:
            self._speed_step = speed_step
        if moving is not None:
            self._moving = moving

    async def stop(self) -> None:
        self._running = False
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self._task = None

    async def _tick_loop(self) -> None:
        dt = 1.0 / self._tick_hz
        try:
            while self._running:
                if self._moving:
                    speed_ms = SPEED_STEPS[self._speed_step] * 1000.0 / 3600.0
                    dist_m = speed_ms * dt
                    rad = math.radians(self._heading)
                    self._lat += (dist_m * math.cos(rad)) / 111_320
                    self._lng += (dist_m * math.sin(rad)) / (
                        111_320 * math.cos(math.radians(self._lat))
                    )
                    jlat, jlng = apply_position_jitter(
                        self._lat, self._lng, self._jitter_m
                    )
                    await self._device.set_location(jlat, jlng)
                    await self._on_position(jlat, jlng)
                await asyncio.sleep(dt)
        except asyncio.CancelledError:
            pass
        finally:
            self._running = False
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/unit/test_joystick.py -v`
Expected: 6 passed.

- [ ] **Step 5: Commit**

```bash
git add src/mhn_walker/simulator/joystick.py tests/unit/test_joystick.py
git commit -m "feat: joystick engine with heading control and speed steps"
```

---

### Task 8: Mode Manager

**Files:**
- Create: `src/mhn_walker/simulator/mode_manager.py`
- Create: `tests/unit/test_mode_manager.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/unit/test_mode_manager.py
import asyncio
import pytest
from mhn_walker.simulator.mode_manager import ModeManager


class StubEngine:
    def __init__(self):
        self.started = False
        self.stopped = False
        self._running = False

    @property
    def is_running(self) -> bool:
        return self._running

    async def start(self, **kwargs):
        self.started = True
        self._running = True

    async def stop(self):
        self.stopped = True
        self._running = False


async def test_switch_starts_engine():
    mgr = ModeManager()
    eng = StubEngine()
    await mgr.switch(eng, "teleport")
    assert eng.started is True
    assert mgr.current_mode == "teleport"


async def test_switch_stops_previous():
    mgr = ModeManager()
    eng1 = StubEngine()
    eng2 = StubEngine()
    await mgr.switch(eng1, "walk")
    await mgr.switch(eng2, "joystick")
    assert eng1.stopped is True
    assert eng2.started is True
    assert mgr.current_mode == "joystick"


async def test_stop_clears_mode():
    mgr = ModeManager()
    eng = StubEngine()
    await mgr.switch(eng, "teleport")
    await mgr.stop()
    assert eng.stopped is True
    assert mgr.current_mode == "none"


async def test_stop_when_nothing_running():
    mgr = ModeManager()
    await mgr.stop()
    assert mgr.current_mode == "none"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/unit/test_mode_manager.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write the implementation**

```python
# src/mhn_walker/simulator/mode_manager.py
import asyncio


class ModeManager:
    def __init__(self):
        self._current = None
        self._lock = asyncio.Lock()
        self._mode_name: str = "none"

    @property
    def current_mode(self) -> str:
        return self._mode_name

    async def switch(self, engine, mode_name: str, **start_kwargs) -> None:
        async with self._lock:
            if self._current is not None and self._current.is_running:
                await self._current.stop()
            self._current = engine
            self._mode_name = mode_name
            await engine.start(**start_kwargs)

    async def stop(self) -> None:
        async with self._lock:
            if self._current is not None and self._current.is_running:
                await self._current.stop()
            self._current = None
            self._mode_name = "none"
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/unit/test_mode_manager.py -v`
Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add src/mhn_walker/simulator/mode_manager.py tests/unit/test_mode_manager.py
git commit -m "feat: mode manager with serialized engine switching"
```

---

### Task 9: Tunnel Supervisor

**Files:**
- Create: `src/mhn_walker/tunnel/supervisor.py`
- Create: `tests/unit/test_tunnel.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/unit/test_tunnel.py
import asyncio
import pytest
from mhn_walker.tunnel.supervisor import TunnelSupervisor, TunnelState


class FakeProcess:
    def __init__(self, alive=True):
        self.returncode = None if alive else 1
        self.terminated = False

    def terminate(self):
        self.terminated = True
        self.returncode = -15


async def make_spawn_fn(process: FakeProcess, info: dict):
    async def spawn(password: str):
        return info, process
    return spawn


@pytest.fixture
def tunnel_info():
    return {"host": "fd00::1", "port": 60000}


async def test_start_sets_running(tunnel_info):
    proc = FakeProcess(alive=True)
    spawn = await make_spawn_fn(proc, tunnel_info)
    sup = TunnelSupervisor(health_interval=100.0, max_retries=1, spawn_fn=spawn)
    info = await sup.start("password123")
    assert info == tunnel_info
    assert sup.state == TunnelState.RUNNING
    await sup.stop()


async def test_stop_terminates_process(tunnel_info):
    proc = FakeProcess(alive=True)
    spawn = await make_spawn_fn(proc, tunnel_info)
    sup = TunnelSupervisor(health_interval=100.0, max_retries=1, spawn_fn=spawn)
    await sup.start("password123")
    await sup.stop()
    assert proc.terminated is True
    assert sup.state == TunnelState.STOPPED


async def test_health_check_detects_dead_process(tunnel_info):
    proc = FakeProcess(alive=True)
    spawn = await make_spawn_fn(proc, tunnel_info)
    state_changes = []

    sup = TunnelSupervisor(health_interval=0.05, max_retries=0, spawn_fn=spawn)
    sup.on_state_change(lambda s: state_changes.append(s))

    await sup.start("pw")
    proc.returncode = 1
    await asyncio.sleep(0.3)

    assert TunnelState.FAILED in state_changes
    await sup.stop()


async def test_stop_is_safe_when_not_started():
    sup = TunnelSupervisor()
    await sup.stop()
    assert sup.state == TunnelState.STOPPED
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/unit/test_tunnel.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write the implementation**

```python
# src/mhn_walker/tunnel/supervisor.py
import asyncio
import json
import logging
import subprocess
from enum import Enum
from typing import Callable, Awaitable

logger = logging.getLogger(__name__)


class TunnelState(Enum):
    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    RESTARTING = "restarting"
    FAILED = "failed"


class TunnelSupervisor:
    def __init__(
        self,
        health_interval: float = 5.0,
        max_retries: int = 1,
        spawn_fn: Callable | None = None,
    ):
        self._health_interval = health_interval
        self._max_retries = max_retries
        self._spawn_fn = spawn_fn or self._default_spawn
        self._process = None
        self._state = TunnelState.STOPPED
        self._tunnel_info: dict | None = None
        self._health_task: asyncio.Task | None = None
        self._on_state_change: Callable | None = None

    @property
    def state(self) -> TunnelState:
        return self._state

    @property
    def tunnel_info(self) -> dict | None:
        return self._tunnel_info

    def on_state_change(self, callback: Callable) -> None:
        self._on_state_change = callback

    async def start(self, password: str) -> dict:
        self._state = TunnelState.STARTING
        self._tunnel_info, self._process = await self._spawn_fn(password)
        self._state = TunnelState.RUNNING
        self._health_task = asyncio.create_task(self._health_loop(password))
        await self._notify(self._state)
        return self._tunnel_info

    async def stop(self) -> None:
        self._state = TunnelState.STOPPED
        if self._health_task:
            self._health_task.cancel()
            try:
                await self._health_task
            except asyncio.CancelledError:
                pass
            self._health_task = None
        if self._process:
            self._process.terminate()
            self._process = None
        self._tunnel_info = None
        await self._notify(self._state)

    async def _health_loop(self, password: str) -> None:
        failures = 0
        try:
            while self._state == TunnelState.RUNNING:
                await asyncio.sleep(self._health_interval)
                if self._state != TunnelState.RUNNING:
                    break
                if self._is_alive():
                    failures = 0
                else:
                    failures += 1
                    logger.warning("Tunnel health check failed (%d)", failures)
                    if failures >= 2:
                        if await self._try_restart(password):
                            failures = 0
                        else:
                            self._state = TunnelState.FAILED
                            await self._notify(self._state)
                            break
        except asyncio.CancelledError:
            pass

    def _is_alive(self) -> bool:
        return self._process is not None and self._process.returncode is None

    async def _try_restart(self, password: str) -> bool:
        for attempt in range(self._max_retries + 1):
            try:
                self._state = TunnelState.RESTARTING
                await self._notify(self._state)
                if self._process:
                    self._process.terminate()
                self._tunnel_info, self._process = await self._spawn_fn(password)
                self._state = TunnelState.RUNNING
                await self._notify(self._state)
                return True
            except Exception:
                logger.exception("Restart attempt %d failed", attempt)
        return False

    async def _notify(self, state: TunnelState) -> None:
        if self._on_state_change:
            result = self._on_state_change(state)
            if asyncio.iscoroutine(result):
                await result

    @staticmethod
    async def _default_spawn(password: str) -> tuple[dict, subprocess.Popen]:
        proc = subprocess.Popen(
            ["sudo", "-S", "pymobiledevice3", "lockdown", "start-tunnel"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        proc.stdin.write(password.encode() + b"\n")
        proc.stdin.flush()
        line = await asyncio.get_event_loop().run_in_executor(
            None, proc.stdout.readline
        )
        info = json.loads(line.decode())
        return {"host": info["address"], "port": info["port"]}, proc
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/unit/test_tunnel.py -v`
Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add src/mhn_walker/tunnel/ tests/unit/test_tunnel.py
git commit -m "feat: tunnel supervisor with health checks and auto-restart"
```

---

### Task 10: Device Client + Reconnect Wrapper

**Files:**
- Create: `src/mhn_walker/device/client.py`
- Create: `src/mhn_walker/device/reconnect.py`
- Create: `tests/unit/test_device.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/unit/test_device.py
import pytest


class FakeInnerClient:
    def __init__(self):
        self.calls: list = []
        self.connected = False
        self._fail_until: int = 0
        self._attempt: int = 0
        self.connect_count = 0

    async def connect(self, rsd_info: dict) -> None:
        self.connect_count += 1
        self.connected = True

    async def set_location(self, lat: float, lng: float) -> None:
        self._attempt += 1
        if self._attempt <= self._fail_until:
            raise ConnectionError("DVT lost")
        self.calls.append((lat, lng))

    async def clear_location(self) -> None:
        self.calls.append("clear")

    async def disconnect(self) -> None:
        self.connected = False

    def set_fail_until(self, n: int):
        self._fail_until = n
        self._attempt = 0


from mhn_walker.device.reconnect import ReconnectingDeviceClient


async def test_set_location_passthrough():
    inner = FakeInnerClient()
    inner.connected = True
    rc = ReconnectingDeviceClient(inner, lambda: {"host": "::1", "port": 60000})
    await rc.set_location(25.0, 121.0)
    assert inner.calls == [(25.0, 121.0)]


async def test_rebuild_after_consecutive_failures():
    inner = FakeInnerClient()
    inner.connected = True
    inner.set_fail_until(3)

    rc = ReconnectingDeviceClient(
        inner, lambda: {"host": "::1", "port": 60000}, max_dvt_retries=3
    )
    await rc.set_location(25.0, 121.0)
    assert inner.connect_count == 1
    assert (25.0, 121.0) in inner.calls


async def test_no_rebuild_under_threshold():
    inner = FakeInnerClient()
    inner.connected = True
    inner.set_fail_until(1)

    rc = ReconnectingDeviceClient(
        inner, lambda: {"host": "::1", "port": 60000}, max_dvt_retries=3
    )
    await rc.set_location(25.0, 121.0)
    assert inner.connect_count == 0
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/unit/test_device.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write client.py**

```python
# src/mhn_walker/device/client.py
import logging

logger = logging.getLogger(__name__)


class DeviceClient:
    def __init__(self):
        self._dvt = None
        self._loc_sim = None
        self._connected = False

    @property
    def connected(self) -> bool:
        return self._connected

    async def connect(self, rsd_info: dict) -> None:
        from pymobiledevice3.remote.remote_service_discovery import (
            RemoteServiceDiscoveryService,
        )
        from pymobiledevice3.services.dvt.dvt_secure_socket_proxy import (
            DvtSecureSocketProxyService,
        )
        from pymobiledevice3.services.dvt.instruments.location_simulation import (
            LocationSimulation,
        )

        rsd = RemoteServiceDiscoveryService((rsd_info["host"], rsd_info["port"]))
        await rsd.connect()
        self._dvt = DvtSecureSocketProxyService(rsd)
        self._dvt.__enter__()
        self._loc_sim = LocationSimulation(self._dvt)
        self._connected = True
        logger.info("Connected to device via DVT")

    async def set_location(self, lat: float, lng: float) -> None:
        if not self._connected or self._loc_sim is None:
            raise RuntimeError("Not connected to device")
        self._loc_sim.set(lat, lng)

    async def clear_location(self) -> None:
        if not self._connected or self._loc_sim is None:
            raise RuntimeError("Not connected to device")
        self._loc_sim.clear()

    async def disconnect(self) -> None:
        if self._dvt:
            try:
                self._dvt.__exit__(None, None, None)
            except Exception:
                pass
            self._dvt = None
        self._loc_sim = None
        self._connected = False
```

- [ ] **Step 4: Write reconnect.py**

```python
# src/mhn_walker/device/reconnect.py
import logging
from typing import Callable, Awaitable

logger = logging.getLogger(__name__)


class ReconnectingDeviceClient:
    def __init__(
        self,
        client,
        get_rsd_info: Callable[[], dict],
        max_dvt_retries: int = 3,
        on_reconnecting: Callable[[], Awaitable] | None = None,
        on_reconnected: Callable[[], Awaitable] | None = None,
    ):
        self._client = client
        self._get_rsd_info = get_rsd_info
        self._max_dvt = max_dvt_retries
        self._failures = 0
        self._on_reconnecting = on_reconnecting
        self._on_reconnected = on_reconnected

    @property
    def connected(self) -> bool:
        return self._client.connected

    async def connect(self, rsd_info: dict) -> None:
        await self._client.connect(rsd_info)

    async def set_location(self, lat: float, lng: float) -> None:
        try:
            await self._client.set_location(lat, lng)
            self._failures = 0
        except Exception:
            self._failures += 1
            logger.warning("set_location failed (%d/%d)", self._failures, self._max_dvt)
            if self._failures >= self._max_dvt:
                await self._rebuild()
                await self._client.set_location(lat, lng)
                self._failures = 0

    async def clear_location(self) -> None:
        await self._client.clear_location()

    async def disconnect(self) -> None:
        await self._client.disconnect()

    async def _rebuild(self) -> None:
        logger.warning("Rebuilding DVT session after %d failures", self._failures)
        if self._on_reconnecting:
            await self._on_reconnecting()
        await self._client.disconnect()
        rsd_info = self._get_rsd_info()
        await self._client.connect(rsd_info)
        if self._on_reconnected:
            await self._on_reconnected()
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `pytest tests/unit/test_device.py -v`
Expected: 3 passed.

- [ ] **Step 6: Commit**

```bash
git add src/mhn_walker/device/ tests/unit/test_device.py
git commit -m "feat: device client with DVT wrapper and reconnect logic"
```

---

### Task 11: WebSocket Broadcaster

**Files:**
- Create: `src/mhn_walker/ws/position.py`

- [ ] **Step 1: Write the implementation**

```python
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
```

- [ ] **Step 2: Commit**

```bash
git add src/mhn_walker/ws/
git commit -m "feat: WebSocket broadcaster and joystick input endpoint"
```

---

### Task 12: FastAPI Routes

**Files:**
- Create: `src/mhn_walker/routes/connect.py`
- Create: `src/mhn_walker/routes/teleport.py`
- Create: `src/mhn_walker/routes/walk.py`
- Create: `src/mhn_walker/routes/joystick.py`
- Create: `src/mhn_walker/routes/favorites.py`

- [ ] **Step 1: Write connect.py**

```python
# src/mhn_walker/routes/connect.py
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
```

- [ ] **Step 2: Write teleport.py**

```python
# src/mhn_walker/routes/teleport.py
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
```

- [ ] **Step 3: Write walk.py route**

```python
# src/mhn_walker/routes/walk.py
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
```

- [ ] **Step 4: Write joystick.py route**

```python
# src/mhn_walker/routes/joystick.py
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
```

- [ ] **Step 5: Write favorites.py route**

```python
# src/mhn_walker/routes/favorites.py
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
```

- [ ] **Step 6: Commit**

```bash
git add src/mhn_walker/routes/
git commit -m "feat: REST routes for connect, teleport, walk, joystick, and favorites"
```

---

### Task 13: App Wiring

**Files:**
- Modify: `src/mhn_walker/app.py` (replace skeleton)

- [ ] **Step 1: Wire up app.py with full lifespan and route registration**

```python
# src/mhn_walker/app.py
import atexit
import signal
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from mhn_walker.config import Config
from mhn_walker.device.client import DeviceClient
from mhn_walker.device.reconnect import ReconnectingDeviceClient
from mhn_walker.routing.osrm import OSRMClient
from mhn_walker.simulator.joystick import JoystickEngine
from mhn_walker.simulator.mode_manager import ModeManager
from mhn_walker.simulator.teleport import TeleportEngine
from mhn_walker.simulator.walk import WalkEngine
from mhn_walker.storage.db import init_db
from mhn_walker.storage.favorites import FavoritesDAO
from mhn_walker.tunnel.supervisor import TunnelSupervisor
from mhn_walker.ws.position import PositionBroadcaster, ws_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    cfg = Config()
    db = await init_db(cfg.db_path)
    broadcaster = PositionBroadcaster()
    osrm = OSRMClient(cfg.osrm_url)
    tunnel = TunnelSupervisor(cfg.tunnel_health_interval, cfg.tunnel_max_retries)
    raw_device = DeviceClient()
    device = ReconnectingDeviceClient(
        raw_device,
        get_rsd_info=lambda: tunnel.tunnel_info,
        max_dvt_retries=cfg.dvt_max_retries,
        on_reconnecting=lambda: broadcaster.send_event(
            {"type": "status", "tunnel": "reconnecting", "device": False}
        ),
        on_reconnected=lambda: broadcaster.send_event(
            {"type": "status", "tunnel": "running", "device": True}
        ),
    )
    mode_mgr = ModeManager()

    async def on_position(lat: float, lng: float) -> None:
        await broadcaster.broadcast(lat, lng)

    teleport = TeleportEngine(device, on_position)
    walk = WalkEngine(
        device, on_position, cfg.walk_tick_hz, cfg.jitter_meters, cfg.jitter_speed_pct
    )
    joystick = JoystickEngine(
        device, on_position, cfg.joystick_tick_hz, cfg.jitter_meters
    )

    app.state.config = cfg
    app.state.db = db
    app.state.favorites = FavoritesDAO(db)
    app.state.broadcaster = broadcaster
    app.state.osrm = osrm
    app.state.tunnel = tunnel
    app.state.device = device
    app.state.mode_mgr = mode_mgr
    app.state.teleport = teleport
    app.state.walk = walk
    app.state.joystick = joystick

    def cleanup():
        if tunnel._process:
            tunnel._process.terminate()

    atexit.register(cleanup)
    signal.signal(signal.SIGTERM, lambda *_: cleanup())

    yield

    await mode_mgr.stop()
    await device.disconnect()
    await tunnel.stop()
    await osrm.close()
    await db.close()


def create_app() -> FastAPI:
    app = FastAPI(title="MHN Walker", lifespan=lifespan)

    from mhn_walker.routes import connect, teleport, walk, joystick, favorites

    app.include_router(connect.router, prefix="/api")
    app.include_router(teleport.router, prefix="/api")
    app.include_router(walk.router, prefix="/api")
    app.include_router(joystick.router, prefix="/api")
    app.include_router(favorites.router, prefix="/api")
    app.include_router(ws_router)

    web_dir = Path(__file__).parent.parent.parent / "web"
    if web_dir.is_dir():
        app.mount("/", StaticFiles(directory=str(web_dir), html=True), name="static")

    return app
```

- [ ] **Step 2: Verify import chain**

Run: `python -c "from mhn_walker.app import create_app; print('OK')"`
Expected: `OK` (may warn about missing pymobiledevice3 if not installed, but import succeeds because it's lazy).

- [ ] **Step 3: Commit**

```bash
git add src/mhn_walker/app.py
git commit -m "feat: wire app lifespan, routes, and WebSocket into FastAPI app"
```

---

### Task 14: Frontend — HTML + CSS + JS

**Files:**
- Create: `web/index.html`
- Create: `web/style.css`
- Create: `web/app.js`

- [ ] **Step 1: Write index.html**

```html
<!-- web/index.html -->
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>MHN Walker</title>
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
  <link rel="stylesheet" href="/style.css" />
</head>
<body>

<div id="status-bar">
  <span id="chip-tunnel" class="chip red">Tunnel</span>
  <span id="chip-device" class="chip red">Device</span>
  <span id="device-info"></span>
</div>

<div id="main">
  <div id="map"></div>
  <div id="sidebar">
    <div id="connect-section">
      <input type="password" id="sudo-pw" placeholder="sudo password" />
      <button id="btn-connect">Connect</button>
      <button id="btn-disconnect" disabled>Disconnect</button>
    </div>

    <div id="mode-tabs">
      <button class="tab active" data-mode="teleport">Teleport</button>
      <button class="tab" data-mode="walk">Walk</button>
      <button class="tab" data-mode="joystick">Joystick</button>
    </div>

    <div id="panel-teleport" class="panel">
      <p class="hint">Click the map to teleport.</p>
      <div id="teleport-coords"></div>
      <button id="btn-save-location" class="primary" style="margin-top:6px">Save Location</button>
    </div>

    <div id="panel-walk" class="panel hidden">
      <div class="row">
        <label><input type="checkbox" id="walk-snap" /> Snap to road</label>
      </div>
      <div id="speed-pills">
        <button class="pill active" data-speed="walk">Walk</button>
        <button class="pill" data-speed="run">Run</button>
        <button class="pill" data-speed="bike">Bike</button>
      </div>
      <div id="walk-info"></div>
      <div class="row">
        <button id="btn-walk-start">Start</button>
        <button id="btn-walk-pause" disabled>Pause</button>
        <button id="btn-walk-stop" disabled>Stop</button>
      </div>
      <p class="hint">Click the map to add waypoints.</p>
      <ul id="waypoint-list"></ul>
      <button id="btn-clear-waypoints">Clear</button>
      <button id="btn-save-route" class="primary" style="margin-top:6px">Save Route</button>
    </div>

    <div id="panel-joystick" class="panel hidden">
      <div id="joystick-speed-pills">
        <button class="pill active" data-speed="walk">Walk</button>
        <button class="pill" data-speed="run">Run</button>
        <button class="pill" data-speed="bike">Bike</button>
      </div>
      <div id="joystick-container">
        <div id="joystick">
          <div id="joystick-knob"></div>
        </div>
      </div>
      <p class="hint">Drag the joystick or use arrow keys / WASD. Space = cycle speed.</p>
      <div class="row">
        <button id="btn-joy-start">Start</button>
        <button id="btn-joy-stop" disabled>Stop</button>
      </div>
    </div>

    <hr />

    <div id="favorites-section">
      <h3>Favorites</h3>
      <div id="fav-locations"><h4>Locations</h4><ul id="fav-loc-list"></ul></div>
      <div id="fav-routes"><h4>Routes</h4><ul id="fav-route-list"></ul></div>
    </div>
  </div>
</div>

<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script src="/app.js"></script>
</body>
</html>
```

- [ ] **Step 2: Write style.css**

```css
/* web/style.css */
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; height: 100vh; display: flex; flex-direction: column; background: #111; color: #eee; }
#status-bar { display: flex; align-items: center; gap: 8px; padding: 6px 12px; background: #1a1a1e; border-bottom: 1px solid #333; font-size: 13px; }
.chip { padding: 2px 10px; border-radius: 10px; font-size: 11px; }
.chip.green { background: rgba(52,199,89,0.2); color: #34c759; }
.chip.red { background: rgba(255,69,58,0.2); color: #ff453a; }
.chip.amber { background: rgba(255,159,10,0.2); color: #ff9f0a; }
#device-info { margin-left: auto; opacity: 0.6; font-size: 11px; }
#main { display: flex; flex: 1; overflow: hidden; }
#map { flex: 1; }
#sidebar { width: 280px; background: #1a1a1e; padding: 12px; overflow-y: auto; display: flex; flex-direction: column; gap: 10px; border-left: 1px solid #333; }
#connect-section { display: flex; gap: 6px; flex-wrap: wrap; }
#connect-section input { flex: 1; padding: 6px; background: #222; border: 1px solid #444; color: #eee; border-radius: 4px; font-size: 12px; }
button { padding: 6px 12px; border: none; border-radius: 4px; cursor: pointer; font-size: 12px; background: #333; color: #eee; }
button:hover { background: #444; }
button:disabled { opacity: 0.4; cursor: default; }
button.primary { background: #007aff; }
button.primary:hover { background: #0066dd; }
#mode-tabs { display: flex; gap: 4px; }
.tab { flex: 1; text-align: center; padding: 8px; background: #222; border-radius: 4px; }
.tab.active { background: #007aff; color: #fff; }
.panel { font-size: 13px; }
.hidden { display: none; }
.hint { font-size: 11px; opacity: 0.5; margin: 4px 0; }
.row { display: flex; gap: 6px; margin: 6px 0; }
#speed-pills, #joystick-speed-pills { display: flex; gap: 4px; margin: 6px 0; }
.pill { padding: 4px 10px; border-radius: 12px; background: #222; font-size: 11px; }
.pill.active { background: #007aff; color: #fff; }
#btn-walk-start, #btn-joy-start { background: #007aff; }
#waypoint-list { list-style: none; font-size: 12px; max-height: 120px; overflow-y: auto; }
#waypoint-list li { padding: 3px 0; border-bottom: 1px solid #222; }
#favorites-section h3 { font-size: 14px; margin-bottom: 6px; }
#favorites-section h4 { font-size: 12px; opacity: 0.6; margin: 4px 0; }
#favorites-section ul { list-style: none; font-size: 12px; }
#favorites-section li { display: flex; justify-content: space-between; padding: 3px 0; border-bottom: 1px solid #222; cursor: pointer; }
#favorites-section li:hover { background: #222; }
.fav-del { color: #ff453a; cursor: pointer; font-size: 11px; }
hr { border: none; border-top: 1px solid #333; margin: 4px 0; }

/* Joystick */
#joystick-container { display: flex; justify-content: center; margin: 12px 0; }
#joystick { width: 100px; height: 100px; border-radius: 50%; background: radial-gradient(circle, rgba(255,255,255,0.15), rgba(255,255,255,0.05)); border: 1px solid rgba(255,255,255,0.2); position: relative; }
#joystick-knob { width: 36px; height: 36px; border-radius: 50%; background: #fff; position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); box-shadow: 0 2px 6px rgba(0,0,0,0.4); cursor: grab; }
```

- [ ] **Step 3: Write app.js**

```javascript
// web/app.js
(function () {
  "use strict";

  const API = "";
  let map, marker, pathLine, waypointMarkers = [], waypoints = [];
  let currentMode = "teleport";
  let walkSpeed = "walk";
  let joystickSpeed = "walk";
  let ws = null;
  let joystickWs = null;
  let joystickActive = false;

  // --- Map init ---
  function initMap() {
    map = L.map("map").setView([25.033, 121.565], 14);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: "&copy; OSM contributors",
    }).addTo(map);

    marker = L.circleMarker([0, 0], {
      radius: 7, color: "#007aff", fillColor: "#007aff", fillOpacity: 1, weight: 2,
    });

    pathLine = L.polyline([], { color: "#007aff", weight: 3, opacity: 0.7 }).addTo(map);

    map.on("click", onMapClick);
  }

  // --- WebSocket ---
  function connectWs() {
    const proto = location.protocol === "https:" ? "wss:" : "ws:";
    ws = new WebSocket(`${proto}//${location.host}/ws/position`);
    ws.onmessage = (e) => {
      const data = JSON.parse(e.data);
      if (data.type === "position") {
        updateMarker(data.lat, data.lng);
      } else if (data.type === "status") {
        updateChips(data);
      }
    };
    ws.onclose = () => setTimeout(connectWs, 2000);
  }

  function connectJoystickWs() {
    const proto = location.protocol === "https:" ? "wss:" : "ws:";
    joystickWs = new WebSocket(`${proto}//${location.host}/ws/joystick`);
    joystickWs.onclose = () => setTimeout(connectJoystickWs, 2000);
  }

  function updateMarker(lat, lng) {
    if (!marker._map) marker.addTo(map);
    marker.setLatLng([lat, lng]);
  }

  function updateChips(data) {
    const tc = document.getElementById("chip-tunnel");
    const dc = document.getElementById("chip-device");
    if (data.tunnel === "running") { tc.className = "chip green"; }
    else if (data.tunnel === "reconnecting" || data.tunnel === "restarting") { tc.className = "chip amber"; }
    else { tc.className = "chip red"; }
    dc.className = data.device ? "chip green" : "chip red";
  }

  // --- Map click handler ---
  function onMapClick(e) {
    const { lat, lng } = e.latlng;
    if (currentMode === "teleport") {
      doTeleport(lat, lng);
    } else if (currentMode === "walk") {
      addWaypoint(lat, lng);
    }
  }

  // --- Teleport ---
  let lastTeleportPos = null;

  async function doTeleport(lat, lng) {
    if (lastTeleportPos) {
      const d = haversineKm(lastTeleportPos[0], lastTeleportPos[1], lat, lng);
      if (d > 10 && !confirm(`Distance: ${d.toFixed(1)} km — this may be detected as anomalous. Continue?`)) {
        return;
      }
    }
    const res = await fetch(`${API}/api/teleport`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ lat, lng }),
    });
    const data = await res.json();
    lastTeleportPos = [lat, lng];
    document.getElementById("teleport-coords").textContent =
      `${lat.toFixed(6)}, ${lng.toFixed(6)}`;
  }

  function haversineKm(lat1, lng1, lat2, lng2) {
    const R = 6371;
    const dLat = (lat2 - lat1) * Math.PI / 180;
    const dLng = (lng2 - lng1) * Math.PI / 180;
    const a = Math.sin(dLat / 2) ** 2 + Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) * Math.sin(dLng / 2) ** 2;
    return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  }

  // --- Walk ---
  function addWaypoint(lat, lng) {
    waypoints.push([lat, lng]);
    const m = L.circleMarker([lat, lng], {
      radius: 5, color: "#ff9f0a", fillColor: "#ff9f0a", fillOpacity: 1,
    }).addTo(map);
    waypointMarkers.push(m);
    pathLine.setLatLngs(waypoints);
    renderWaypointList();
  }

  function clearWaypoints() {
    waypoints = [];
    waypointMarkers.forEach((m) => map.removeLayer(m));
    waypointMarkers = [];
    pathLine.setLatLngs([]);
    renderWaypointList();
  }

  function renderWaypointList() {
    const ul = document.getElementById("waypoint-list");
    ul.innerHTML = waypoints
      .map((w, i) => `<li>${i + 1}. ${w[0].toFixed(5)}, ${w[1].toFixed(5)}</li>`)
      .join("");
  }

  async function startWalk() {
    if (waypoints.length < 2) return alert("Need at least 2 waypoints");
    const snap = document.getElementById("walk-snap").checked;
    const res = await fetch(`${API}/api/walk/start`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ waypoints, snap, speed: walkSpeed }),
    });
    const data = await res.json();
    document.getElementById("walk-info").textContent =
      `${data.snapped ? "Snapped" : "Polyline"} · ${(data.distance_m / 1000).toFixed(2)} km · ${data.points_count} pts`;
    document.getElementById("btn-walk-start").disabled = true;
    document.getElementById("btn-walk-pause").disabled = false;
    document.getElementById("btn-walk-stop").disabled = false;
  }

  async function pauseWalk() {
    await fetch(`${API}/api/walk/pause`, { method: "POST" });
    document.getElementById("btn-walk-pause").textContent = "Resume";
    document.getElementById("btn-walk-pause").onclick = resumeWalk;
  }

  async function resumeWalk() {
    await fetch(`${API}/api/walk/resume`, { method: "POST" });
    document.getElementById("btn-walk-pause").textContent = "Pause";
    document.getElementById("btn-walk-pause").onclick = pauseWalk;
  }

  async function stopWalk() {
    await fetch(`${API}/api/walk/stop`, { method: "POST" });
    document.getElementById("btn-walk-start").disabled = false;
    document.getElementById("btn-walk-pause").disabled = true;
    document.getElementById("btn-walk-stop").disabled = true;
  }

  // --- Joystick ---
  async function startJoystick() {
    const center = map.getCenter();
    const pos = marker._map ? marker.getLatLng() : center;
    await fetch(`${API}/api/joystick/start`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ lat: pos.lat, lng: pos.lng }),
    });
    joystickActive = true;
    document.getElementById("btn-joy-start").disabled = true;
    document.getElementById("btn-joy-stop").disabled = false;
  }

  async function stopJoystick() {
    await fetch(`${API}/api/joystick/stop`, { method: "POST" });
    joystickActive = false;
    document.getElementById("btn-joy-start").disabled = false;
    document.getElementById("btn-joy-stop").disabled = true;
  }

  function sendJoystickUpdate(heading, moving) {
    if (joystickWs && joystickWs.readyState === WebSocket.OPEN) {
      joystickWs.send(JSON.stringify({ heading, speed_step: joystickSpeed, moving }));
    }
  }

  // --- Joystick drag ---
  function initJoystickDrag() {
    const pad = document.getElementById("joystick");
    const knob = document.getElementById("joystick-knob");
    let dragging = false;

    function onMove(x, y) {
      const rect = pad.getBoundingClientRect();
      const cx = rect.left + rect.width / 2;
      const cy = rect.top + rect.height / 2;
      const dx = x - cx;
      const dy = y - cy;
      const maxR = rect.width / 2 - 18;
      const dist = Math.min(Math.sqrt(dx * dx + dy * dy), maxR);
      const angle = Math.atan2(dx, -dy);
      const heading = ((angle * 180) / Math.PI + 360) % 360;
      const kx = Math.sin(angle) * dist;
      const ky = -Math.cos(angle) * dist;
      knob.style.transform = `translate(calc(-50% + ${kx}px), calc(-50% + ${ky}px))`;
      sendJoystickUpdate(heading, dist > 5);
    }

    function resetKnob() {
      knob.style.transform = "translate(-50%, -50%)";
      sendJoystickUpdate(0, false);
    }

    knob.addEventListener("pointerdown", (e) => {
      dragging = true;
      knob.setPointerCapture(e.pointerId);
    });
    document.addEventListener("pointermove", (e) => { if (dragging) onMove(e.clientX, e.clientY); });
    document.addEventListener("pointerup", () => { if (dragging) { dragging = false; resetKnob(); } });
  }

  // --- Keyboard joystick ---
  const keyState = { up: false, down: false, left: false, right: false };
  function updateKeyboardJoystick() {
    if (!joystickActive) return;
    let heading = null;
    let moving = false;
    if (keyState.up && !keyState.down) { heading = 0; moving = true; }
    if (keyState.down && !keyState.up) { heading = 180; moving = true; }
    if (keyState.right && !keyState.left) { heading = heading === null ? 90 : heading === 0 ? 45 : heading === 180 ? 135 : 90; moving = true; }
    if (keyState.left && !keyState.right) { heading = heading === null ? 270 : heading === 0 ? 315 : heading === 180 ? 225 : 270; moving = true; }
    sendJoystickUpdate(heading ?? 0, moving);
  }

  document.addEventListener("keydown", (e) => {
    if (e.target.tagName === "INPUT") return;
    const k = e.key.toLowerCase();
    if (k === "arrowup" || k === "w") { keyState.up = true; updateKeyboardJoystick(); }
    if (k === "arrowdown" || k === "s") { keyState.down = true; updateKeyboardJoystick(); }
    if (k === "arrowleft" || k === "a") { keyState.left = true; updateKeyboardJoystick(); }
    if (k === "arrowright" || k === "d") { keyState.right = true; updateKeyboardJoystick(); }
    if (k === " " && currentMode === "joystick") {
      e.preventDefault();
      const steps = ["walk", "run", "bike"];
      const idx = (steps.indexOf(joystickSpeed) + 1) % 3;
      joystickSpeed = steps[idx];
      activatePills("joystick-speed-pills", joystickSpeed);
    }
  });

  document.addEventListener("keyup", (e) => {
    const k = e.key.toLowerCase();
    if (k === "arrowup" || k === "w") keyState.up = false;
    if (k === "arrowdown" || k === "s") keyState.down = false;
    if (k === "arrowleft" || k === "a") keyState.left = false;
    if (k === "arrowright" || k === "d") keyState.right = false;
    updateKeyboardJoystick();
  });

  // --- Mode tabs ---
  function switchMode(mode) {
    currentMode = mode;
    document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t.dataset.mode === mode));
    document.querySelectorAll(".panel").forEach((p) => p.classList.add("hidden"));
    document.getElementById("panel-" + mode).classList.remove("hidden");
  }

  function activatePills(containerId, speed) {
    document.querySelectorAll(`#${containerId} .pill`).forEach((p) =>
      p.classList.toggle("active", p.dataset.speed === speed)
    );
  }

  // --- Connect ---
  async function doConnect() {
    const pw = document.getElementById("sudo-pw").value;
    if (!pw) return;
    const res = await fetch(`${API}/api/connect`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ password: pw }),
    });
    if (res.ok) {
      document.getElementById("sudo-pw").value = "";
      document.getElementById("btn-connect").disabled = true;
      document.getElementById("btn-disconnect").disabled = false;
      updateChips({ tunnel: "running", device: true });
    }
  }

  async function doDisconnect() {
    await fetch(`${API}/api/disconnect`, { method: "POST" });
    document.getElementById("btn-connect").disabled = false;
    document.getElementById("btn-disconnect").disabled = true;
    updateChips({ tunnel: "stopped", device: false });
  }

  // --- Favorites ---
  async function loadFavorites() {
    const [locs, routes] = await Promise.all([
      fetch(`${API}/api/favorites/locations`).then((r) => r.json()),
      fetch(`${API}/api/favorites/routes`).then((r) => r.json()),
    ]);
    renderFavLocations(locs);
    renderFavRoutes(routes);
  }

  function renderFavLocations(locs) {
    const ul = document.getElementById("fav-loc-list");
    ul.innerHTML = locs
      .map(
        (l) =>
          `<li data-lat="${l.lat}" data-lng="${l.lng}">` +
          `<span>\u2605 ${l.name}</span>` +
          `<span class="fav-del" data-id="${l.id}" data-type="loc">\u2715</span></li>`
      )
      .join("");
  }

  function renderFavRoutes(routes) {
    const ul = document.getElementById("fav-route-list");
    ul.innerHTML = routes
      .map(
        (r) =>
          `<li data-route='${JSON.stringify(r.waypoints)}' data-mode="${r.mode}">` +
          `<span>\u25CA ${r.name}</span>` +
          `<span class="fav-del" data-id="${r.id}" data-type="route">\u2715</span></li>`
      )
      .join("");
  }

  async function deleteFav(type, id) {
    const endpoint = type === "loc" ? "locations" : "routes";
    await fetch(`${API}/api/favorites/${endpoint}/${id}`, { method: "DELETE" });
    loadFavorites();
  }

  async function saveFavLocation() {
    const name = prompt("Name this location:");
    if (!name) return;
    const pos = marker.getLatLng();
    await fetch(`${API}/api/favorites/locations`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, lat: pos.lat, lng: pos.lng }),
    });
    loadFavorites();
  }

  async function saveFavRoute() {
    if (waypoints.length < 2) return alert("Need at least 2 waypoints");
    const name = prompt("Name this route:");
    if (!name) return;
    const snap = document.getElementById("walk-snap").checked;
    await fetch(`${API}/api/favorites/routes`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, mode: snap ? "snap" : "polyline", waypoints }),
    });
    loadFavorites();
  }

  // --- Event bindings ---
  function bindEvents() {
    document.getElementById("btn-connect").onclick = doConnect;
    document.getElementById("btn-disconnect").onclick = doDisconnect;
    document.getElementById("btn-save-location").onclick = saveFavLocation;
    document.getElementById("btn-save-route").onclick = saveFavRoute;

    document.querySelectorAll(".tab").forEach((t) =>
      t.addEventListener("click", () => switchMode(t.dataset.mode))
    );

    document.querySelectorAll("#speed-pills .pill").forEach((p) =>
      p.addEventListener("click", () => { walkSpeed = p.dataset.speed; activatePills("speed-pills", walkSpeed); })
    );
    document.querySelectorAll("#joystick-speed-pills .pill").forEach((p) =>
      p.addEventListener("click", () => { joystickSpeed = p.dataset.speed; activatePills("joystick-speed-pills", joystickSpeed); })
    );

    document.getElementById("btn-walk-start").onclick = startWalk;
    document.getElementById("btn-walk-pause").onclick = pauseWalk;
    document.getElementById("btn-walk-stop").onclick = stopWalk;
    document.getElementById("btn-clear-waypoints").onclick = clearWaypoints;

    document.getElementById("btn-joy-start").onclick = startJoystick;
    document.getElementById("btn-joy-stop").onclick = stopJoystick;

    document.getElementById("favorites-section").addEventListener("click", (e) => {
      const del = e.target.closest(".fav-del");
      if (del) {
        e.stopPropagation();
        deleteFav(del.dataset.type, del.dataset.id);
        return;
      }
      const li = e.target.closest("li");
      if (!li) return;
      if (li.dataset.lat) {
        doTeleport(parseFloat(li.dataset.lat), parseFloat(li.dataset.lng));
      } else if (li.dataset.route) {
        const wps = JSON.parse(li.dataset.route);
        clearWaypoints();
        wps.forEach((w) => addWaypoint(w[0], w[1]));
        switchMode("walk");
      }
    });

    initJoystickDrag();
  }

  // --- Init ---
  function init() {
    initMap();
    connectWs();
    connectJoystickWs();
    bindEvents();
    loadFavorites();
  }

  document.addEventListener("DOMContentLoaded", init);
})();
```

- [ ] **Step 4: Verify frontend loads**

Run: `python -m mhn_walker`
Open: `http://127.0.0.1:8080` in browser.
Expected: Map renders, sidebar visible, tabs switch. (Device functions won't work without iPhone.)

- [ ] **Step 5: Commit**

```bash
git add web/
git commit -m "feat: frontend with Leaflet map, mode tabs, joystick, and favorites"
```

---

### Task 15: Integration Tests

**Files:**
- Create: `tests/integration/test_routes.py`

- [ ] **Step 1: Write integration tests for routes**

```python
# tests/integration/test_routes.py
import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock, MagicMock

from mhn_walker.app import create_app
from mhn_walker.tunnel.supervisor import TunnelState


@pytest.fixture
def app():
    application = create_app()

    application.state.tunnel = MagicMock()
    application.state.tunnel.state = TunnelState.RUNNING
    application.state.tunnel.tunnel_info = {"host": "::1", "port": 60000}
    application.state.tunnel.start = AsyncMock(return_value={"host": "::1", "port": 60000})
    application.state.tunnel.stop = AsyncMock()

    device_mock = AsyncMock()
    device_mock.connected = True
    device_mock.set_location = AsyncMock()
    device_mock.clear_location = AsyncMock()
    device_mock.connect = AsyncMock()
    device_mock.disconnect = AsyncMock()
    application.state.device = device_mock

    from mhn_walker.simulator.teleport import TeleportEngine
    from mhn_walker.simulator.walk import WalkEngine
    from mhn_walker.simulator.joystick import JoystickEngine
    from mhn_walker.simulator.mode_manager import ModeManager
    from mhn_walker.ws.position import PositionBroadcaster
    from mhn_walker.routing.osrm import OSRMClient

    broadcaster = PositionBroadcaster()

    async def on_pos(lat, lng):
        await broadcaster.broadcast(lat, lng)

    application.state.broadcaster = broadcaster
    application.state.mode_mgr = ModeManager()
    application.state.teleport = TeleportEngine(device_mock, on_pos)
    application.state.walk = WalkEngine(device_mock, on_pos, tick_hz=10.0, jitter_meters=0.0, jitter_speed_pct=0.0)
    application.state.joystick = JoystickEngine(device_mock, on_pos, tick_hz=10.0, jitter_meters=0.0)
    application.state.osrm = OSRMClient()

    return application


@pytest.fixture
async def client(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def test_status(client):
    resp = await client.get("/api/status")
    assert resp.status_code == 200
    body = resp.json()
    assert "tunnel" in body
    assert "device" in body
    assert "mode" in body


async def test_teleport(client, app):
    resp = await client.post("/api/teleport", json={"lat": 25.033, "lng": 121.565})
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
    app.state.device.set_location.assert_awaited_with(25.033, 121.565)


async def test_teleport_invalid_lat(client):
    resp = await client.post("/api/teleport", json={"lat": 999, "lng": 121.565})
    assert resp.status_code == 422


async def test_favorites_crud(client):
    resp = await client.post(
        "/api/favorites/locations", json={"name": "Home", "lat": 25.0, "lng": 121.0}
    )
    assert resp.status_code == 200
    loc_id = resp.json()["id"]

    resp = await client.get("/api/favorites/locations")
    assert len(resp.json()) == 1
    assert resp.json()[0]["name"] == "Home"

    resp = await client.delete(f"/api/favorites/locations/{loc_id}")
    assert resp.json()["deleted"] is True

    resp = await client.get("/api/favorites/locations")
    assert len(resp.json()) == 0
```

Note: The favorites integration test requires the DB to be initialized. The test app doesn't go through the lifespan. Add a fixture that sets up the DB:

Update the `app` fixture to include:
```python
    from mhn_walker.storage.db import init_db
    from mhn_walker.storage.favorites import FavoritesDAO
    import asyncio

    # This needs to happen in an async context, so we make it a separate step
```

Actually, since we need async setup, change the fixture:

```python
@pytest.fixture
async def app():
    application = create_app()

    # ... same mocks as above ...

    from mhn_walker.storage.db import init_db
    from mhn_walker.storage.favorites import FavoritesDAO
    db = await init_db(":memory:")
    application.state.db = db
    application.state.favorites = FavoritesDAO(db)

    yield application

    await db.close()
```

- [ ] **Step 2: Run integration tests**

Run: `pytest tests/integration/test_routes.py -v`
Expected: 4 passed.

- [ ] **Step 3: Commit**

```bash
git add tests/integration/
git commit -m "feat: integration tests for routes with mocked device"
```

---

### Task 16: README + Manual Smoke Doc

**Files:**
- Create: `README.md`
- Create: `docs/manual-smoke.md`

- [ ] **Step 1: Write README.md**

```markdown
# MHN Walker

GPS location simulator for iOS 17+ devices using pymobiledevice3.
Provides a web-based map UI with three movement modes for Monster Hunter Now.

> **Disclaimer:** This tool is for personal and educational use on your own device.
> Use at your own risk. GPS simulation may violate the terms of service of
> location-based games. The authors are not responsible for any consequences.

## Requirements

- macOS
- Python 3.11+
- iPhone with iOS 17+ connected via USB
- Developer mode enabled on the iPhone

## Install

```bash
pip install -e ".[dev]"
```

## Usage

```bash
python -m mhn_walker
```

Open http://127.0.0.1:8080 in your browser.

1. Enter your sudo password and click **Connect** (required for the lockdown tunnel).
2. Choose a mode: **Teleport**, **Walk**, or **Joystick**.
3. Interact with the map.

### Modes

- **Teleport** — Click the map to instantly set your location.
- **Walk** — Click to add waypoints, toggle snap-to-road, pick speed (walk/run/bike), press Start.
- **Joystick** — Drag the virtual joystick or use arrow keys / WASD. Space cycles speed.

### Keyboard Shortcuts (Joystick Mode)

| Key | Action |
|---|---|
| Arrow keys / WASD | Move |
| Space | Cycle walk → run → bike |

## Known Limitations

- Only GPS is simulated. Step counter, barometer, and other sensors are unaffected.
- OSRM public demo server may rate-limit under heavy use.
- pymobiledevice3 DVT sessions can be unstable on some iOS versions (see issue #572).

## Development

```bash
pytest                    # run all tests
pytest tests/unit/        # unit only
pytest tests/integration/ # integration only
coverage run -m pytest && coverage report
```

## License

MIT
```

- [ ] **Step 2: Write docs/manual-smoke.md**

```markdown
# Manual Smoke Tests

Run these with a real iPhone connected before each release.

## Setup

1. iPhone with iOS 17+ connected via USB
2. Developer mode enabled
3. `python -m mhn_walker` running
4. Browser open at http://127.0.0.1:8080

## Checklist

- [ ] **Connect** — Enter sudo password, click Connect. Status chips turn green.
- [ ] **Teleport** — Click a location (e.g., Taipei 101: 25.0340, 121.5645). Open Apple Maps on iPhone — pin should appear at that location.
- [ ] **Walk (polyline)** — Add 3+ waypoints forming a ~500m path. Uncheck snap-to-road. Start. Marker moves along the path. iPhone Maps updates.
- [ ] **Walk (snap-to-road)** — Same path but check snap-to-road. Confirm route follows real roads (polyline count higher than waypoint count).
- [ ] **Walk pause/resume** — During walk, click Pause. Marker stops. Click Resume. Marker continues.
- [ ] **Walk stop** — Click Stop mid-walk. Marker stops. Controls reset.
- [ ] **Joystick** — Switch to Joystick, Start. Press W/arrow-up. Marker moves north. Press Space to cycle speed — marker moves faster.
- [ ] **Joystick drag** — Drag the virtual joystick pad. Marker follows heading.
- [ ] **Unplug/replug** — Unplug USB. Status chips turn red. Plug back in. Status recovers (no new sudo prompt needed).
- [ ] **Tunnel kill** — In another terminal: `sudo kill $(pgrep -f 'lockdown start-tunnel')`. Chip turns red/amber. App auto-restarts tunnel. Chip returns to green.
- [ ] **Save favorite location** — After teleporting, verify the location can be saved to favorites and recalled.
- [ ] **Save favorite route** — After defining waypoints, save as favorite. Reload page. Click the saved route — waypoints load.
- [ ] **Delete favorite** — Click X on a favorite. Verify it's removed.
```

- [ ] **Step 3: Commit**

```bash
git add README.md docs/manual-smoke.md
git commit -m "docs: README with usage guide and manual smoke test checklist"
```

---

### Task 17: Final Verification

- [ ] **Step 1: Run full test suite**

Run: `pytest -v`
Expected: All unit and integration tests pass.

- [ ] **Step 2: Run coverage check**

Run: `coverage run -m pytest && coverage report --show-missing`
Expected: Overall >= 80%. `simulator/` >= 90%.

- [ ] **Step 3: Start the app and verify in browser**

Run: `python -m mhn_walker`
Open: `http://127.0.0.1:8080`
Verify: Map loads. Tabs switch. Sidebar controls render. WebSocket connects (check browser console — no errors).

- [ ] **Step 4: Final commit if any fixups needed**

```bash
git add -A
git commit -m "chore: final fixups from verification pass"
```

---

## Deferred: usbmux Device Monitoring

The spec calls for `usbmux.PyMobileDevice3Subscriber` to watch device attach/detach events with automatic engine stop on detach and DVT reconnect on reattach. This requires a persistent background listener thread and tighter integration with pymobiledevice3 internals that benefit from testing with a real device.

**Recommended follow-up:** Add a Task 18 in a separate plan iteration that:
1. Adds `src/mhn_walker/device/monitor.py` with a `DeviceMonitor` that subscribes to usbmux events
2. Wires it into the app lifespan to auto-stop engines on detach and rebuild DVT on reattach
3. Pushes `device_disconnected` / `device_reconnected` events through the broadcaster
