from pymongo import MongoClient

from app.config.settings import (
    MONGO_URI
)

# CLIENT
client = MongoClient(
    MONGO_URI
)

# DATABASE
db = client["trustchain_ai"]

# COLLECTIONS
users_collection = db["users"]

reports_collection = db[
    "verification_reports"
]

import certifi
from pymongo import MongoClient

from app.config.settings import MONGO_URI

client = MongoClient(
    MONGO_URI,
    tlsCAFile=certifi.where(),
    serverSelectionTimeoutMS=15000,
    connectTimeoutMS=15000,
    socketTimeoutMS=20000,
)

db = client["trustchain_ai"]
users_collection = db["users"]
reports_collection = db["reports"]