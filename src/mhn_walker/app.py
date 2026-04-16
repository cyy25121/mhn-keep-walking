import atexit
import signal
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from mhn_walker.config import Config
from mhn_walker.device.client import DeviceClient
from mhn_walker.device.reconnect import ReconnectingDeviceClient
from mhn_walker.routing.osrm import OSRMClient
from mhn_walker.simulator.joystick import JoystickEngine
from mhn_walker.simulator.mode_manager import ModeManager
from mhn_walker.simulator.teleport import TeleportEngine
from mhn_walker.simulator.walk import WalkEngine
from mhn_walker.storage.db import init_db
from mhn_walker.storage.favorites import FavoritesDAO
from mhn_walker.tunnel.supervisor import TunnelSupervisor
from mhn_walker.ws.position import PositionBroadcaster, ws_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    cfg = Config()
    db = await init_db(cfg.db_path)
    broadcaster = PositionBroadcaster()
    osrm = OSRMClient(cfg.osrm_url)
    tunnel = TunnelSupervisor(cfg.tunnel_health_interval, cfg.tunnel_max_retries)
    raw_device = DeviceClient()
    device = ReconnectingDeviceClient(
        raw_device,
        get_rsd_info=lambda: tunnel.tunnel_info,
        max_dvt_retries=cfg.dvt_max_retries,
        on_reconnecting=lambda: broadcaster.send_event(
            {"type": "status", "tunnel": "reconnecting", "device": False}
        ),
        on_reconnected=lambda: broadcaster.send_event(
            {"type": "status", "tunnel": "running", "device": True}
        ),
    )
    mode_mgr = ModeManager()

    async def on_position(lat: float, lng: float) -> None:
        await broadcaster.broadcast(lat, lng)

    teleport = TeleportEngine(device, on_position)
    walk = WalkEngine(
        device, on_position, cfg.walk_tick_hz, cfg.jitter_meters, cfg.jitter_speed_pct
    )
    joystick = JoystickEngine(
        device, on_position, cfg.joystick_tick_hz, cfg.jitter_meters
    )

    app.state.config = cfg
    app.state.db = db
    app.state.favorites = FavoritesDAO(db)
    app.state.broadcaster = broadcaster
    app.state.osrm = osrm
    app.state.tunnel = tunnel
    app.state.device = device
    app.state.mode_mgr = mode_mgr
    app.state.teleport = teleport
    app.state.walk = walk
    app.state.joystick = joystick

    def cleanup():
        if tunnel._process:
            tunnel._process.terminate()

    atexit.register(cleanup)
    signal.signal(signal.SIGTERM, lambda *_: cleanup())

    yield

    await mode_mgr.stop()
    await device.disconnect()
    await tunnel.stop()
    await osrm.close()
    await db.close()


def create_app() -> FastAPI:
    app = FastAPI(title="MHN Walker", lifespan=lifespan)

    from mhn_walker.routes import connect, teleport, walk, joystick, favorites

    app.include_router(connect.router, prefix="/api")
    app.include_router(teleport.router, prefix="/api")
    app.include_router(walk.router, prefix="/api")
    app.include_router(joystick.router, prefix="/api")
    app.include_router(favorites.router, prefix="/api")
    app.include_router(ws_router)

    web_dir = Path(__file__).parent.parent.parent / "web"
    if web_dir.is_dir():
        app.mount("/", StaticFiles(directory=str(web_dir), html=True), name="static")

    return app
