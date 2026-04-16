# tests/conftest.py
from dataclasses import dataclass


@dataclass
class FakeDeviceClient:
    """Spy that records set_location calls."""
    calls: list = None
    should_fail: bool = False
    fail_count: int = 0

    def __post_init__(self):
        if self.calls is None:
            self.calls = []

    async def set_location(self, lat: float, lng: float) -> None:
        if self.should_fail:
            self.fail_count += 1
            raise ConnectionError("DVT session lost")
        self.calls.append((lat, lng))

    async def clear_location(self) -> None:
        self.calls.append("clear")
