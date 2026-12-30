from typing import Annotated, List

import fastapi
from fastapi import Depends, HTTPException, status

from models.model_potholes import Pothole, reponse_model

router = fastapi.APIRouter()

NEARBY_RADIUS_M = 8000
TRAVELING_RADIUS_M = 1000


def parse_position(current_position: str) -> tuple[float, float]:
    """Parse a '<lat>,<lon>' path segment, rejecting anything else with a 422."""
    try:
        lat_str, lon_str = current_position.split(',')
        lat, lon = float(lat_str), float(lon_str)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                            detail='Invalid position, use <lat>,<lon> e.g. 54.6,-5.93')
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                            detail='Position out of range, use <lat>,<lon> e.g. 54.6,-5.93')
    return lat, lon


Position = Annotated[tuple[float, float], Depends(parse_position)]


def near(lat: float, lon: float, radius_m: int) -> dict:
    """Mongo filter for points within radius_m metres, nearest first."""
    return {'location': {'$near': {
        '$geometry': {'type': 'Point', 'coordinates': [lon, lat]},
        '$maxDistance': radius_m,
    }}}


@router.get('/api/all', response_description='All defects returned', status_code=status.HTTP_200_OK)
async def defects() -> List[Pothole]:
    return await Pothole.find_all().to_list()


@router.get('/api/all/count', response_description='All defects count', status_code=status.HTTP_200_OK)
async def defects_count() -> int:
    return await Pothole.find_all().count()


# The loader only stores pothole defect types, so these match /api/all
@router.get('/api/potholes', response_description='Potholes returned', status_code=status.HTTP_200_OK)
async def potholes() -> List[Pothole]:
    return await Pothole.find_all().to_list()


@router.get('/api/potholes/count', response_description='Potholes count', status_code=status.HTTP_200_OK)
async def potholes_count() -> int:
    return await Pothole.find_all().count()


@router.get('/api/potholes/{ir}', response_description='Single pothole', status_code=status.HTTP_200_OK)
async def single_pothole(ir: str) -> Pothole:
    single_pothole_entry = await Pothole.get(ir)
    if single_pothole_entry is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f'Work order {ir} not found')
    return single_pothole_entry


@router.get('/api/potholes/location/{current_position}',
            response_description='Potholes within 8 km, nearest first, excluding those with a works order issued',
            status_code=status.HTTP_200_OK)
async def potholes_within_8km(position: Position):
    lat, lon = position
    potholes = await Pothole.find(
        near(lat, lon, NEARBY_RADIUS_M),
        Pothole.status != 'Works Order Issued',
    ).to_list()
    return reponse_model(potholes, "Potholes data retrieved successfully")


@router.get('/api/potholes/traveling/{current_position}',
            response_description='Potholes within 1 km, nearest first',
            status_code=status.HTTP_200_OK)
async def potholes_within_close_proximity(position: Position):
    lat, lon = position
    potholes = await Pothole.find(near(lat, lon, TRAVELING_RADIUS_M)).to_list()
    return reponse_model(potholes, "Potholes data retrieved successfully")
