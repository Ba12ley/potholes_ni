"""
Long-running job that clears and reloads the pothole data once a month.

Runs at 03:00 UTC on the 1st of each month. On startup it also reloads if the data
is missing or wasn't refreshed this month (e.g. the box was down on the 1st).
"""
import asyncio
import logging
import os
from datetime import datetime, timezone

from dotenv import load_dotenv

from db.database_mongo import init_ni_potholes_db
from models.model_potholes import Pothole, SCHEMA_VERSION
from services.refresh_data import refresh_data

log = logging.getLogger('updater')

GEOJSON_PATH = 'data/potholes.geojson'
RUN_HOUR_UTC = 3
RETRY_SECONDS = 60 * 60


def start_of_month(now: datetime) -> datetime:
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def next_run(now: datetime) -> datetime:
    run = start_of_month(now).replace(hour=RUN_HOUR_UTC)
    if run <= now:
        year, month = (now.year + 1, 1) if now.month == 12 else (now.year, now.month + 1)
        run = run.replace(year=year, month=month)
    return run


async def needs_refresh(now: datetime) -> bool:
    if not os.path.exists(GEOJSON_PATH) or await Pothole.count() == 0:
        return True
    # Data written by an older version of the loader can't be read by the API
    outdated = await Pothole.get_pymongo_collection().find_one({'schema_version': {'$ne': SCHEMA_VERSION}})
    if outdated is not None:
        return True
    last_refresh = datetime.fromtimestamp(os.path.getmtime(GEOJSON_PATH), timezone.utc)
    return last_refresh < start_of_month(now)


async def main():
    client = await init_ni_potholes_db(os.environ['MONGODB_URL'])
    try:
        while True:
            now = datetime.now(timezone.utc)
            if await needs_refresh(now):
                try:
                    await refresh_data()
                except Exception:
                    log.exception('Refresh failed, retrying in %ds', RETRY_SECONDS)
                    await asyncio.sleep(RETRY_SECONDS)
                    continue
            run = next_run(datetime.now(timezone.utc))
            log.info('Next refresh at %s', run.isoformat())
            await asyncio.sleep((run - datetime.now(timezone.utc)).total_seconds())
    finally:
        await client.close()


if __name__ == '__main__':
    load_dotenv('.env')
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s: %(message)s')
    asyncio.run(main())
