from typing import Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class MongoDBManager:
    """Manages the asynchronous MongoDB client and database reference."""

    client: Optional[AsyncIOMotorClient] = None
    db: Optional[AsyncIOMotorDatabase] = None


mongo_manager = MongoDBManager()


async def connect_to_mongo() -> None:
    """Initialize MongoDB connection and create required indexes."""
    settings = get_settings()
    logger.info("Connecting to MongoDB at %s (db=%s)", settings.MONGODB_URL, settings.DATABASE_NAME)
    mongo_manager.client = AsyncIOMotorClient(settings.MONGODB_URL)
    mongo_manager.db = mongo_manager.client[settings.DATABASE_NAME]
    await ensure_indexes(mongo_manager.db)
    logger.info("MongoDB connection established and indexes verified")


async def close_mongo_connection() -> None:
    """Close the MongoDB client connection."""
    if mongo_manager.client is not None:
        mongo_manager.client.close()
        mongo_manager.client = None
        mongo_manager.db = None
        logger.info("MongoDB connection closed")


async def ensure_indexes(db: AsyncIOMotorDatabase) -> None:
    """Create indexes for optimal query performance and data integrity."""
    await db["users"].create_index([("email", ASCENDING)], unique=True)
    await db["documents"].create_index(
        [("user_id", ASCENDING), ("created_at", DESCENDING)]
    )
    await db["documents"].create_index(
        [("user_id", ASCENDING), ("file_hash", ASCENDING)]
    )
    await db["chat_sessions"].create_index(
        [("user_id", ASCENDING), ("updated_at", DESCENDING)]
    )
    await db["chat_messages"].create_index(
        [("session_id", ASCENDING), ("created_at", ASCENDING)]
    )


def get_database() -> AsyncIOMotorDatabase:
    """FastAPI dependency returning the active MongoDB database instance."""
    if mongo_manager.db is None:
        raise RuntimeError("Database connection is not initialized.")
    return mongo_manager.db
