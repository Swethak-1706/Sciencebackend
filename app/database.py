import os
from pathlib import Path

from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient


load_dotenv(Path(__file__).resolve().parents[1] / ".env")

mongodb_uri = os.getenv("MONGODB_URI") or os.getenv("MONGO_URI")
db_name = os.getenv("DB_NAME") or os.getenv("MONGO_DB_NAME")

if not mongodb_uri:
    raise RuntimeError("MONGODB_URI (or MONGO_URI) is not set")

if not db_name:
    raise RuntimeError("DB_NAME (or MONGO_DB_NAME) is not set")

client = AsyncIOMotorClient(
    mongodb_uri,
    serverSelectionTimeoutMS=5000,
    connectTimeoutMS=5000,
    socketTimeoutMS=10000,
)
db = client[db_name]

sessions_collection = db["sessions"]
performance_collection = db["performance"]
survival_results_collection = db["survival_results"]

users_collection = sessions_collection
