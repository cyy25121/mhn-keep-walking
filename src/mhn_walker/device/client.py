import logging

logger = logging.getLogger(__name__)

class DeviceClient:
    def __init__(self):
        self._dvt = None
        self._loc_sim = None
        self._connected = False

    @property
    def connected(self) -> bool:
        return self._connected

    async def connect(self, rsd_info: dict) -> None:
        from pymobiledevice3.remote.remote_service_discovery import RemoteServiceDiscoveryService
        from pymobiledevice3.services.dvt.dvt_secure_socket_proxy import DvtSecureSocketProxyService
        from pymobiledevice3.services.dvt.instruments.location_simulation import LocationSimulation

        rsd = RemoteServiceDiscoveryService((rsd_info["host"], rsd_info["port"]))
        await rsd.connect()
        self._dvt = DvtSecureSocketProxyService(rsd)
        self._dvt.__enter__()
        self._loc_sim = LocationSimulation(self._dvt)
        self._connected = True
        logger.info("Connected to device via DVT")

    async def set_location(self, lat: float, lng: float) -> None:
        if not self._connected or self._loc_sim is None:
            raise RuntimeError("Not connected to device")
        self._loc_sim.set(lat, lng)

    async def clear_location(self) -> None:
        if not self._connected or self._loc_sim is None:
            raise RuntimeError("Not connected to device")
        self._loc_sim.clear()

    async def disconnect(self) -> None:
        if self._dvt:
            try:
                self._dvt.__exit__(None, None, None)
            except Exception:
                pass
            self._dvt = None
        self._loc_sim = None
        self._connected = False
