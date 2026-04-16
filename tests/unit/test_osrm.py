import math
import pytest
import httpx
import respx
from mhn_walker.routing.osrm import OSRMClient

@pytest.fixture
def client():
    return OSRMClient("https://router.project-osrm.org")

SAMPLE_OSRM_RESPONSE = {
    "code": "Ok",
    "routes": [{"geometry": {"coordinates": [[121.565, 25.033], [121.566, 25.034], [121.570, 25.040]]}, "distance": 850.5, "duration": 612.0}],
}

@respx.mock
async def test_snap_to_road_success(client):
    respx.get("https://router.project-osrm.org/route/v1/foot/121.565,25.033;121.57,25.04").mock(
        return_value=httpx.Response(200, json=SAMPLE_OSRM_RESPONSE)
    )
    result = await client.resolve([(25.033, 121.565), (25.040, 121.570)], snap=True)
    assert result.snapped is True
    assert result.distance_m == 850.5
    assert result.duration_s == 612.0
    assert result.points[0] == (25.033, 121.565)
    assert result.points[-1] == (25.040, 121.570)

@respx.mock
async def test_snap_fallback_on_http_error(client):
    respx.get(url__startswith="https://router.project-osrm.org/route/").mock(return_value=httpx.Response(500))
    result = await client.resolve([(25.033, 121.565), (25.040, 121.570)], snap=True)
    assert result.snapped is False
    assert len(result.points) == 2

async def test_polyline_mode_no_http(client):
    result = await client.resolve([(25.033, 121.565), (25.040, 121.570)], snap=False)
    assert result.snapped is False
    assert result.points == [(25.033, 121.565), (25.040, 121.570)]
    assert result.distance_m > 0

async def test_single_point(client):
    result = await client.resolve([(25.033, 121.565)], snap=True)
    assert result.points == [(25.033, 121.565)]
    assert result.distance_m == 0.0
