import logging
from typing import Optional
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.collection import Collection
from app.core.config import settings

# Create a module specific logger
logger = logging.getLogger(__name__)

_mongo_client: Optional[MongoClient] = None


def connect_to_mongo(verify: bool = False) -> MongoClient:
    """Initializes and optionally pings the MongoDB connection."""
    global _mongo_client
    if _mongo_client is None:
        uri = settings.resolved_mongo_uri
        if not uri:
            raise ValueError("MONGODB_URI is not set in configuration or .env.")

        logger.info("Connecting to MongoDB Atlas...")
        _mongo_client = MongoClient(
            uri,
            maxPoolSize=50,
            minPoolSize=5,
            serverSelectionTimeoutMS=5000,
        )

    if verify:
        _mongo_client.admin.command("ping")
        logger.info("Successfully connected to MongoDB Atlas.")

    return _mongo_client


def close_mongo_connection() -> None:
    """Closes the MongoDB connection pool."""
    global _mongo_client
    if _mongo_client is not None:
        logger.info("Closing MongoDB Atlas connection pool...")
        _mongo_client.close()
        _mongo_client = None
        logger.info("MongoDB Atlas connection closed.")


def get_mongo_client() -> MongoClient:
    """Returns active MongoClient or connects if not already initialized."""
    global _mongo_client
    if _mongo_client is None:
        return connect_to_mongo()
    return _mongo_client


def get_db(db_name: Optional[str] = None) -> Database:
    """Helper to return target database instance."""
    client = get_mongo_client()
    target_db = db_name or settings.MONGODB_DATABASE
    return client[target_db]


def get_collection(
    collection_name: Optional[str] = None, db_name: Optional[str] = None
) -> Collection:
    """Helper to return target collection instance."""
    db = get_db(db_name)
    target_collection = collection_name or settings.MONGODB_COLLECTION
    return db[target_collection]
