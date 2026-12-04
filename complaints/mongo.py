import os
from functools import lru_cache
from pymongo import MongoClient
from pymongo.errors import PyMongoError

@lru_cache(maxsize=1)
def get_database():
    uri = os.getenv("MONGODB_URI")
    database_name = os.getenv("MONGODB_DATABASE", "road_damage_portal")

    if not uri:
        raise RuntimeError(
            "MONGODB_URI is missing. Add your MongoDB connection string to the .env file."
        )

    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    client.admin.command("ping")
    return client[database_name]

def get_complaints():
    return get_database()["road_complaints"]

def get_repairs():
    return get_database()["repair_records"]
