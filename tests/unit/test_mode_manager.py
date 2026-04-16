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
