from beanie import init_beanie
from pymongo import AsyncMongoClient
from models import model_potholes


async def init_ni_potholes_db(conn_str):
    client = AsyncMongoClient(conn_str)
    await init_beanie(database=client.ni_potholes, document_models=[model_potholes.Pothole])
    return client
