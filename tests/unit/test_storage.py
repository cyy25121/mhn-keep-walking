import pytest
from mhn_walker.storage.db import init_db
from mhn_walker.storage.favorites import FavoritesDAO

@pytest.fixture
async def dao():
    db = await init_db(":memory:")
    yield FavoritesDAO(db)
    await db.close()

async def test_add_and_list_locations(dao):
    loc_id = await dao.add_location("Home", 25.033, 121.565)
    assert loc_id is not None
    locs = await dao.list_locations()
    assert len(locs) == 1
    assert locs[0].name == "Home"
    assert locs[0].lat == 25.033
    assert locs[0].lng == 121.565

async def test_delete_location(dao):
    loc_id = await dao.add_location("Office", 25.040, 121.570)
    deleted = await dao.delete_location(loc_id)
    assert deleted is True
    assert await dao.list_locations() == []

async def test_delete_nonexistent_location(dao):
    deleted = await dao.delete_location(9999)
    assert deleted is False

async def test_add_and_list_routes(dao):
    wps = [(25.033, 121.565), (25.040, 121.570)]
    route_id = await dao.add_route("Egg Loop", "snap", wps)
    assert route_id is not None
    routes = await dao.list_routes()
    assert len(routes) == 1
    assert routes[0].name == "Egg Loop"
    assert routes[0].mode == "snap"
    assert routes[0].waypoints == wps

async def test_delete_route(dao):
    wps = [(25.033, 121.565), (25.040, 121.570)]
    route_id = await dao.add_route("Loop", "polyline", wps)
    deleted = await dao.delete_route(route_id)
    assert deleted is True
    assert await dao.list_routes() == []

async def test_locations_ordered_newest_first(dao):
    await dao.add_location("A", 1.0, 1.0)
    await dao.add_location("B", 2.0, 2.0)
    locs = await dao.list_locations()
    assert locs[0].name == "B"
    assert locs[1].name == "A"
