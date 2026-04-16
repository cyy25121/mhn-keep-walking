import logging
from typing import Callable, Awaitable

logger = logging.getLogger(__name__)

class ReconnectingDeviceClient:
    def __init__(self, client, get_rsd_info: Callable[[], dict], max_dvt_retries: int = 3, on_reconnecting: Callable[[], Awaitable] | None = None, on_reconnected: Callable[[], Awaitable] | None = None):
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
        rebuilt = False
        while True:
            try:
                await self._client.set_location(lat, lng)
                self._failures = 0
                return
            except Exception:
                self._failures += 1
                logger.warning("set_location failed (%d/%d)", self._failures, self._max_dvt)
                if self._failures >= self._max_dvt and not rebuilt:
                    await self._rebuild()
                    self._failures = 0
                    rebuilt = True
                elif self._failures >= self._max_dvt:
                    raise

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
