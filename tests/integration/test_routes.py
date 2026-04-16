import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock, MagicMock

from mhn_walker.app import create_app
from mhn_walker.tunnel.supervisor import TunnelState


@pytest.fixture
async def app():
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

    from mhn_walker.storage.db import init_db
    from mhn_walker.storage.favorites import FavoritesDAO
    db = await init_db(":memory:")
    application.state.db = db
    application.state.favorites = FavoritesDAO(db)

    yield application

    await db.close()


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
