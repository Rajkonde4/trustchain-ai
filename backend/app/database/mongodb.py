import os
import certifi
from pymongo import MongoClient

from app.config.settings import MONGO_URI

USERS_COLLECTION = os.getenv("USERS_COLLECTION", "users")
REPORTS_COLLECTION = os.getenv("REPORTS_COLLECTION", "verification_reports")

client = MongoClient(
    MONGO_URI,
    tlsCAFile=certifi.where(),
    serverSelectionTimeoutMS=15000,
    connectTimeoutMS=15000,
    socketTimeoutMS=20000,
)

db = client["trustchain_ai"]
users_collection = db[USERS_COLLECTION]
reports_collection = db[REPORTS_COLLECTION]