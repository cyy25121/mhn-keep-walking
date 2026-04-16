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
