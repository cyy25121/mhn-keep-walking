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
