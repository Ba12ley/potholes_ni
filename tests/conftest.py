import os

import pytest
from beanie import init_beanie
from pymongo import AsyncMongoClient

from models.model_potholes import Pothole

TEST_DB = 'ni_potholes_test'


def _table(ref, detail, status, easting=297606, northing=432070, recorded='2026-08-11T08:16:00'):
    # Mirrors the feed, including its trailing-space padding
    return (f'<Table><INSTRUCTION_REFERENCE>{ref}</INSTRUCTION_REFERENCE>'
            f'<DEFECT_DETAIL>{detail}</DEFECT_DETAIL><RECORDED_DATE>{recorded}</RECORDED_DATE>'
            f'<DEFECT_STATUS>{status:<50}</DEFECT_STATUS>'
            f'<EASTING>{easting}</EASTING><NORTHING>{northing}</NORTHING></Table>')


@pytest.fixture
def sample_xml(tmp_path):
    rows = [
        _table('DCD1', 'BITMAC POTHOLE (CBPH)', 'R2. R3, R4 Awaiting Action'),
        _table('DCD2', 'ASPHALT POTHOLE (CAPH)', 'Works Order Issued', easting=333000, northing=374000),
        _table('DCD3', 'BITMAC POTHOLE (CBPH)', 'Completed'),
        _table('DCD4', 'ASPHALT POTHOLE (CAPH)', 'Archive'),
        _table('DCD5', 'BITMAC EDGE DETERIORATION (CBED)', 'Defect Checking'),
        _table('DCD6', 'ASPHALT POTHOLE (FAPH)', 'Defect Checking'),
        _table('?', 'BITMAC POTHOLE (CBPH)', 'Further Information Required'),
        _table('DCD1', 'BITMAC POTHOLE (CBPH)', 'Defect Checking'),
    ]
    path = tmp_path / 'feed.xml'
    path.write_text(f'<ODR_SURFACE_DEFECTS_2026>{"".join(rows)}</ODR_SURFACE_DEFECTS_2026>')
    return path


@pytest.fixture
async def db():
    """A real, throwaway Mongo database. Set MONGODB_TEST_URL to run these tests."""
    url = os.environ.get('MONGODB_TEST_URL')
    if not url:
        pytest.skip('MONGODB_TEST_URL not set')
    client = AsyncMongoClient(url)
    await client.drop_database(TEST_DB)
    await init_beanie(database=client[TEST_DB], document_models=[Pothole])
    yield client[TEST_DB]
    await client.drop_database(TEST_DB)
    await client.close()
