import pytest

from models.model_potholes import Pothole
from services.refresh_data import parse_defects, reload_potholes


def test_parse_keeps_only_open_potholes_with_a_work_order(sample_xml):
    records = list(parse_defects(sample_xml))

    # Completed/Archive, other defect types, '?' and the repeated DCD1 are dropped
    assert [r['id'] for r in records] == ['DCD1', 'DCD2']


def test_parse_strips_padding_and_converts_coordinates(sample_xml):
    first = next(parse_defects(sample_xml))

    assert first['status'] == 'R2. R3, R4 Awaiting Action'
    assert (first['lat'], first['lon']) == (55.126242, -6.470703)
    assert first['location'] == {'type': 'Point', 'coordinates': (-6.470703, 55.126242)}
    assert first['grid'] == 'C 97606 32070'
    assert first['date_recorded'].isoformat() == '2026-08-11T00:00:00'


async def test_reload_replaces_existing_data(db, sample_xml):
    assert await reload_potholes(sample_xml) == 2
    assert await reload_potholes(sample_xml) == 2

    assert await Pothole.count() == 2
    raw = await db['pothole'].find_one({'_id': 'DCD1'})
    assert raw['defect_detail'] == 'BITMAC POTHOLE (CBPH)'
    assert 'location_2dsphere' in await db['pothole'].index_information()
    assert 'pothole_staging' not in await db.list_collection_names()


async def test_reload_keeps_existing_data_when_feed_is_empty(db, sample_xml, tmp_path):
    await reload_potholes(sample_xml)
    empty = tmp_path / 'empty.xml'
    empty.write_text('<ODR_SURFACE_DEFECTS_2026></ODR_SURFACE_DEFECTS_2026>')

    with pytest.raises(RuntimeError):
        await reload_potholes(empty)
    assert await Pothole.count() == 2
