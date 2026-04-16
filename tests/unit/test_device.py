import pytest

class FakeInnerClient:
    def __init__(self):
        self.calls: list = []
        self.connected = False
        self._fail_until: int = 0
        self._attempt: int = 0
        self.connect_count = 0

    async def connect(self, rsd_info: dict) -> None:
        self.connect_count += 1
        self.connected = True

    async def set_location(self, lat: float, lng: float) -> None:
        self._attempt += 1
        if self._attempt <= self._fail_until:
            raise ConnectionError("DVT lost")
        self.calls.append((lat, lng))

    async def clear_location(self) -> None:
        self.calls.append("clear")

    async def disconnect(self) -> None:
        self.connected = False

    def set_fail_until(self, n: int):
        self._fail_until = n
        self._attempt = 0

from mhn_walker.device.reconnect import ReconnectingDeviceClient

async def test_set_location_passthrough():
    inner = FakeInnerClient()
    inner.connected = True
    rc = ReconnectingDeviceClient(inner, lambda: {"host": "::1", "port": 60000})
    await rc.set_location(25.0, 121.0)
    assert inner.calls == [(25.0, 121.0)]

async def test_rebuild_after_consecutive_failures():
    inner = FakeInnerClient()
    inner.connected = True
    inner.set_fail_until(3)
    rc = ReconnectingDeviceClient(inner, lambda: {"host": "::1", "port": 60000}, max_dvt_retries=3)
    await rc.set_location(25.0, 121.0)
    assert inner.connect_count == 1
    assert (25.0, 121.0) in inner.calls

async def test_no_rebuild_under_threshold():
    inner = FakeInnerClient()
    inner.connected = True
    inner.set_fail_until(1)
    rc = ReconnectingDeviceClient(inner, lambda: {"host": "::1", "port": 60000}, max_dvt_retries=3)
    await rc.set_location(25.0, 121.0)
    assert inner.connect_count == 0
