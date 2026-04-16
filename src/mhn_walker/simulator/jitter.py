import math
import random

def apply_position_jitter(lat: float, lng: float, max_meters: float) -> tuple[float, float]:
    if max_meters <= 0:
        return lat, lng
    angle = random.uniform(0, 2 * math.pi)
    distance = random.uniform(0, max_meters)
    dlat = distance * math.cos(angle) / 111_320
    dlng = distance * math.sin(angle) / (111_320 * math.cos(math.radians(lat)))
    return lat + dlat, lng + dlng

def apply_speed_jitter(speed_kmh: float, pct: float) -> float:
    factor = 1.0 + random.uniform(-pct, pct)
    return speed_kmh * factor
