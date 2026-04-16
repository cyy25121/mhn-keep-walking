# src/mhn_walker/config.py
from dataclasses import dataclass


@dataclass
class Config:
    host: str = "127.0.0.1"
    port: int = 8080
    osrm_url: str = "https://router.project-osrm.org"
    db_path: str = "mhn_walker.sqlite"
    speed_walk_kmh: float = 5.0
    speed_run_kmh: float = 10.0
    speed_bike_kmh: float = 20.0
    max_speed_kmh: float = 50.0
    jitter_meters: float = 2.0
    jitter_speed_pct: float = 0.10
    walk_tick_hz: float = 1.0
    joystick_tick_hz: float = 10.0
    tunnel_health_interval: float = 5.0
    tunnel_max_retries: int = 1
    dvt_max_retries: int = 3
