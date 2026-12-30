import json
import os
from pathlib import Path
from models.model_potholes import Pothole, POTHOLE_TYPES
from beanie.odm.operators.find.comparison import In

async def export_potholes_to_geojson(filepath: str = "data/potholes.geojson"):
    potholes = await Pothole.find(
        In(Pothole.defect_detail, POTHOLE_TYPES)).to_list()

    features = []
    for p in potholes:
        feature = {
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [p.lon, p.lat],
            },
            "properties": {
                "instruction_reference": p.id,
                "defect_detail": p.defect_detail,
                "date_recorded": p.date_recorded.isoformat(),
                "status": p.status,
                "easting": p.easting,
                "northing": p.northing,
                "grid": p.grid,
            },
        }
        features.append(feature)

    geojson = {
        "type": "FeatureCollection",
        "features": features,
    }

    # Write then rename, so the web view never reads a half-written file
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.geojson.part')
    tmp.write_text(json.dumps(geojson))
    os.replace(tmp, path)
    print(f"GeoJSON exported to {filepath}")
