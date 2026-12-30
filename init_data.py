"""One-off: download the latest feed and replace the pothole data now."""
import asyncio
import logging
import os

from dotenv import load_dotenv

from db.database_mongo import init_ni_potholes_db
from services.refresh_data import refresh_data


async def main():
    client = await init_ni_potholes_db(os.environ['MONGODB_URL'])
    try:
        await refresh_data()
    finally:
        await client.close()


if __name__ == '__main__':
    load_dotenv('.env')
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s: %(message)s')
    asyncio.run(main())
