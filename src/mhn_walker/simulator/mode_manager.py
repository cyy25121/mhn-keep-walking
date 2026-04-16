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
