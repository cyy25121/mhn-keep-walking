import asyncio
import math
from typing import Callable, Awaitable
from mhn_walker.simulator.jitter import apply_position_jitter

SPEED_STEPS: dict[str, float] = {"walk": 5.0, "run": 10.0, "bike": 20.0}

class JoystickEngine:
    def __init__(self, device, on_position: Callable[..., Awaitable], tick_hz: float = 10.0, jitter_meters: float = 2.0):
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

    def update(self, *, heading: float | None = None, speed_step: str | None = None, moving: bool | None = None) -> None:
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
                    self._lng += (dist_m * math.sin(rad)) / (111_320 * math.cos(math.radians(self._lat)))
                    jlat, jlng = apply_position_jitter(self._lat, self._lng, self._jitter_m)
                    await self._device.set_location(jlat, jlng)
                    await self._on_position(jlat, jlng)
                await asyncio.sleep(dt)
        except asyncio.CancelledError:
            pass
        finally:
            self._running = False
