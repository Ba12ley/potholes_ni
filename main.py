import fastapi
import uvicorn
import os
from dotenv import load_dotenv
from contextlib import asynccontextmanager
from db.database_mongo import init_ni_potholes_db
import views.web_view
from api_calls import potholes

load_dotenv('.env')


@asynccontextmanager
async def lifespan(app: fastapi.FastAPI):
    # Fail startup if Mongo is unreachable, so the container restarts rather than serving errors
    client = await init_ni_potholes_db(os.environ['MONGODB_URL'])
    print("Database initialized")

    # Data loading and the GeoJSON export are owned by updater.py
    yield

    await client.close()
    print("Database shutdown")


api = fastapi.FastAPI(lifespan=lifespan)


def main():
    configure()
    uvicorn.run(api, host="0.0.0.0", port=8000)


def configure():
    api.include_router(potholes.router, tags=['potholes'])
    api.include_router(views.web_view.router, tags=['web_view'])


if __name__ == '__main__':
    main()
else:
    configure()
