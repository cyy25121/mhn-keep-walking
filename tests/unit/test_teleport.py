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
