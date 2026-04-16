import math
from mhn_walker.simulator.jitter import apply_position_jitter, apply_speed_jitter

def test_position_jitter_within_bounds():
    lat, lng = 25.0330, 121.5654
    max_m = 3.0
    for _ in range(1000):
        jlat, jlng = apply_position_jitter(lat, lng, max_m)
        dlat_m = abs(jlat - lat) * 111_320
        dlng_m = abs(jlng - lng) * 111_320 * math.cos(math.radians(lat))
        dist = math.sqrt(dlat_m**2 + dlng_m**2)
        assert dist <= max_m + 0.01

def test_position_jitter_has_variance():
    lat, lng = 25.0330, 121.5654
    samples = [apply_position_jitter(lat, lng, 3.0) for _ in range(100)]
    lats = [s[0] for s in samples]
    assert max(lats) - min(lats) > 0

def test_position_jitter_zero_max_returns_original():
    lat, lng = 25.0330, 121.5654
    jlat, jlng = apply_position_jitter(lat, lng, 0.0)
    assert jlat == lat
    assert jlng == lng

def test_speed_jitter_within_bounds():
    speed = 5.0
    pct = 0.10
    for _ in range(1000):
        s = apply_speed_jitter(speed, pct)
        assert speed * (1 - pct) - 0.01 <= s <= speed * (1 + pct) + 0.01

def test_speed_jitter_mean_near_original():
    speed = 10.0
    samples = [apply_speed_jitter(speed, 0.10) for _ in range(1000)]
    mean = sum(samples) / len(samples)
    assert abs(mean - speed) < 0.5
