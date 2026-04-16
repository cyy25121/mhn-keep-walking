import asyncio
import math
import random
from typing import Callable, Awaitable
from mhn_walker.simulator.jitter import apply_position_jitter

class WalkEngine:
    def __init__(self, device, on_position: Callable[..., Awaitable], tick_hz: float = 1.0, jitter_meters: float = 2.0, jitter_speed_pct: float = 0.10):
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
                jittered = tick_interval * (1.0 + random.uniform(-self._jitter_spd, self._jitter_spd))
                await asyncio.sleep(jittered)
        except asyncio.CancelledError:
            pass
        finally:
            self._running = False

def _interpolate(points: list[tuple[float, float]], step_m: float) -> list[tuple[float, float]]:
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
    a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlng / 2) ** 2
    return 6_371_000 * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
