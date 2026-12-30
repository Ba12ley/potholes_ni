import logging
import os
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

import requests

from models.model_potholes import Pothole, POTHOLE_TYPES
from services.co_ordinate_conversion import xy2latlon, xy2irishgrid
from services.make_geojson import export_potholes_to_geojson

log = logging.getLogger(__name__)

XML_PATH = Path('data/current_year.xml')
EXCLUDED_STATUSES = {'Archive', 'Completed'}
BATCH_SIZE = 1000


def download_xml(url: str, dest: Path = XML_PATH) -> Path:
    """Stream the open data file to disk; it is ~100MB so never hold it in memory."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix('.xml.part')
    with requests.get(url, stream=True, timeout=(10, 300)) as response:
        response.raise_for_status()
        with open(tmp, 'wb') as f:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                f.write(chunk)
    os.replace(tmp, dest)
    log.info('Downloaded %s (%.1f MB)', url, dest.stat().st_size / 1e6)
    return dest


def parse_defects(xml_path: Path):
    """Yield a record per open pothole, parsing the XML incrementally. Needs no database."""
    skipped_no_ref = 0
    seen = set()
    for _, elem in ET.iterparse(xml_path):
        if elem.tag != 'Table':
            continue
        # Values in the feed are padded with trailing spaces
        row = {child.tag: (child.text or '').strip() for child in elem}
        elem.clear()

        if row.get('DEFECT_STATUS') in EXCLUDED_STATUSES or row.get('DEFECT_DETAIL') not in POTHOLE_TYPES:
            continue
        work_order = row.get('INSTRUCTION_REFERENCE', '')
        # Unconfirmed defects have '?' instead of a work order, so can't be keyed
        if not work_order or work_order == '?' or work_order in seen:
            skipped_no_ref += 1
            continue
        seen.add(work_order)

        easting, northing = int(row['EASTING']), int(row['NORTHING'])
        lat, lon = xy2latlon(easting, northing)
        yield dict(
            id=work_order,
            defect_detail=row['DEFECT_DETAIL'],
            date_recorded=datetime.strptime(row['RECORDED_DATE'].split('T')[0], '%Y-%m-%d'),
            easting=easting,
            northing=northing,
            lat=lat,
            lon=lon,
            location={'type': 'Point', 'coordinates': (lon, lat)},
            grid=xy2irishgrid(easting, northing),
            status=row['DEFECT_STATUS'],
        )
    if skipped_no_ref:
        log.warning('Skipped %d rows with a missing or duplicate work order', skipped_no_ref)


async def reload_potholes(xml_path: Path) -> int:
    """
    Load the XML into a staging collection, then swap it in with an atomic rename,
    so the API never serves a half-loaded or empty collection.
    """
    live = Pothole.get_pymongo_collection()
    staging = live.database[f'{live.name}_staging']
    await staging.drop()

    count = 0
    batch = []
    for record in parse_defects(xml_path):
        # Validate against the model so the API can always read what we store
        doc = Pothole(**record).model_dump(exclude={'revision_id'})
        doc['_id'] = doc.pop('id')
        batch.append(doc)
        if len(batch) >= BATCH_SIZE:
            await staging.insert_many(batch)
            count += len(batch)
            batch = []
    if batch:
        await staging.insert_many(batch)
        count += len(batch)

    if count == 0:
        await staging.drop()
        raise RuntimeError('Feed contained no open potholes; keeping existing data')

    # Build indexes before the swap; a rename keeps the source collection's indexes
    await staging.create_indexes(Pothole.Settings.indexes)
    await staging.rename(live.name, dropTarget=True)
    log.info('Loaded %d open potholes', count)
    return count


async def refresh_data() -> int:
    """Download the latest feed, replace the pothole collection and rebuild the GeoJSON."""
    xml_path = download_xml(os.environ['DATA_URL'])
    count = await reload_potholes(xml_path)
    await export_potholes_to_geojson()
    return count
