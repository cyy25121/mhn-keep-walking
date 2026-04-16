import logging

logger = logging.getLogger(__name__)

class DeviceClient:
    def __init__(self):
        self._rsd = None
        self._dvt_cm = None
        self._dvt = None
        self._loc_sim_cm = None
        self._loc_sim = None
        self._connected = False

    @property
    def connected(self) -> bool:
        return self._connected

    async def connect(self, rsd_info: dict) -> None:
        from pymobiledevice3.remote.remote_service_discovery import RemoteServiceDiscoveryService
        from pymobiledevice3.services.dvt.instruments.dvt_provider import DvtProvider
        from pymobiledevice3.services.dvt.instruments.location_simulation import LocationSimulation

        self._rsd = RemoteServiceDiscoveryService((rsd_info["host"], rsd_info["port"]))
        await self._rsd.connect()
        self._dvt_cm = DvtProvider(self._rsd)
        self._dvt = await self._dvt_cm.__aenter__()
        self._loc_sim_cm = LocationSimulation(self._dvt)
        self._loc_sim = await self._loc_sim_cm.__aenter__()
        self._connected = True
        logger.info("Connected to device via DVT")

    async def set_location(self, lat: float, lng: float) -> None:
        if not self._connected or self._loc_sim is None:
            raise RuntimeError("Not connected to device")
        await self._loc_sim.set(lat, lng)

    async def clear_location(self) -> None:
        if not self._connected or self._loc_sim is None:
            raise RuntimeError("Not connected to device")
        await self._loc_sim.clear()

    async def disconnect(self) -> None:
        if self._loc_sim_cm:
            try:
                await self._loc_sim_cm.__aexit__(None, None, None)
            except Exception:
                pass
            self._loc_sim_cm = None
            self._loc_sim = None
        if self._dvt_cm:
            try:
                await self._dvt_cm.__aexit__(None, None, None)
            except Exception:
                pass
            self._dvt_cm = None
            self._dvt = None
        if self._rsd:
            try:
                await self._rsd.close()
            except Exception:
                pass
            self._rsd = None
        self._connected = False
