import httpx
import pytest

from main import api
from services.refresh_data import reload_potholes


@pytest.fixture
async def client():
    # ASGITransport skips the lifespan, so the db fixture provides the database
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=api), base_url='http://test') as c:
        yield c


@pytest.fixture
async def loaded(db, sample_xml):
    await reload_potholes(sample_xml)


async def test_count(client, loaded):
    assert (await client.get('/api/potholes/count')).json() == 2


async def test_single_pothole_by_work_order(client, loaded):
    response = await client.get('/api/potholes/DCD1')
    assert response.status_code == 200
    assert response.json()['_id'] == 'DCD1'


async def test_unknown_work_order_is_404(client, loaded):
    assert (await client.get('/api/potholes/NOPE')).status_code == 404


async def test_traveling_finds_only_points_within_1km(client, loaded):
    # DCD1 is at 55.126242,-6.470703; DCD2 is ~60 km away near Belfast
    response = await client.get('/api/potholes/traveling/55.1300,-6.4707')
    assert [p['_id'] for p in response.json()['data']] == ['DCD1']


async def test_location_excludes_works_order_issued(client, loaded):
    dcd2 = await client.get('/api/potholes/DCD2')
    lat, lon = dcd2.json()['lat'], dcd2.json()['lon']
    response = await client.get(f'/api/potholes/location/{lat},{lon}')
    assert response.json()['data'] == []


@pytest.mark.parametrize('position', ['abc', '54.6', '54.6,-5.9,1', '200,-5.9'])
async def test_bad_position_is_422(client, position):
    assert (await client.get(f'/api/potholes/traveling/{position}')).status_code == 422


async def test_home_page_renders(client):
    response = await client.get('/')
    assert response.status_code == 200
    assert "L.map('map'" in response.text
