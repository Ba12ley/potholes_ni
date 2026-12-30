import datetime
from typing import Literal

from beanie import Document
from pydantic import BaseModel, ConfigDict, Field
from pymongo import ASCENDING, GEOSPHERE, IndexModel

# Bump when the stored document shape changes; the updater reloads on a mismatch
SCHEMA_VERSION = 'version 0.3'

# The only defect types loaded and served
POTHOLE_TYPES = ['ASPHALT POTHOLE (CAPH)', 'BITMAC POTHOLE (CBPH)']


class GeoPoint(BaseModel):
    """GeoJSON point, so Mongo can do radius searches with a 2dsphere index."""
    type: Literal['Point'] = 'Point'
    coordinates: tuple[float, float]  # [lon, lat], GeoJSON order


class Pothole(Document):
    # The DfI work order (INSTRUCTION_REFERENCE) is the primary key, stored as Mongo's _id
    id: str = Field(description='DfI work order (INSTRUCTION_REFERENCE)')
    schema_version: str = SCHEMA_VERSION
    defect_detail: str
    date_recorded: datetime.datetime
    easting: int
    northing: int
    lat: float
    lon: float
    location: GeoPoint
    grid: str
    status: str

    class Settings:
        name = 'pothole'
        indexes = [
            IndexModel([('location', GEOSPHERE)]),
            *(IndexModel([(field, ASCENDING)]) for field in (
                'defect_detail', 'date_recorded', 'easting', 'northing', 'grid', 'status',
            )),
        ]

    model_config = ConfigDict(
        json_schema_extra={
            'example': {
                'id': 'DCD269579639',
                'schema_version': 'version 0.3',
                'defect_detail': 'BITMAC POTHOLE (CBPH)',
                'date_recorded': '2026-08-11T00:00:00',
                'easting': 297606,
                'northing': 432070,
                'lat': 55.126242,
                'lon': -6.470703,
                'location': {'type': 'Point', 'coordinates': [-6.470703, 55.126242]},
                'grid': 'C 97606 32070',
                'status': 'R2. R3, R4 Awaiting Action',
            }
        }
    )


def reponse_model(data, message):
    return {
        "data": data,
        "code": 200,
        "message": message,
    }


def error_response_model(error, code, message):
    return {"error": error, "code": code, "message": message}
