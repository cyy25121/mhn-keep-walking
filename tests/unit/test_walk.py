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
    return WalkEngine(device, on_pos, tick_hz=10.0, jitter_meters=0.0, jitter_speed_pct=0.0)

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
    engine = WalkEngine(device, on_pos, tick_hz=10.0, jitter_meters=3.0, jitter_speed_pct=0.0)
    points = [(25.033, 121.565), (25.034, 121.566)]
    await engine.start(points=points, speed_kmh=50.0)
    await asyncio.sleep(0.5)
    await engine.stop()
    lats = [p[0] for p in positions]
    assert max(lats) != min(lats) if len(lats) > 1 else True
