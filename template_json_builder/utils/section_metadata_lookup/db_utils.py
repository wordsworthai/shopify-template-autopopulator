"""
Database utility functions for querying MongoDB collections.
"""
from typing import Dict, Any, Optional, List, Union
from dataclasses import dataclass
from pymongo.database import Database
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
import logging

from template_json_builder.db.connection import get_mongo_client_from_uri

logger = logging.getLogger(__name__)


@dataclass
class FetchResult:
    """Result object for fetch_from_collection operations."""
    status: bool
    data: List[Dict[str, Any]]
    message: str = ""


async def fetch_from_collection(
    collection_name: str,
    query: Dict[str, Any],
    db_name: str,
    mongo_uri: Optional[str] = None,
    db: Optional[Union[Database, AsyncIOMotorDatabase]] = None
) -> FetchResult:
    """
    Fetch documents from a MongoDB collection.
    
    Args:
        collection_name: Name of the collection to query
        query: MongoDB query dictionary
        db_name: Name of the database
        mongo_uri: MongoDB connection URI (required if db is not provided)
        db: MongoDB database instance (optional, will use mongo_uri if not provided)
        
    Returns:
        FetchResult with status, data (list of documents), and message
    """
    try:
        # Get database instance
        if db is None:
            if mongo_uri is None:
                return FetchResult(
                    status=False,
                    data=[],
                    message="Either mongo_uri or db must be provided"
                )
            client = get_mongo_client_from_uri(mongo_uri)
            db = client[db_name]
        
        # Get collection
        collection = db[collection_name]
        
        # Check if collection exists
        if isinstance(db, AsyncIOMotorDatabase):
            collection_names = await db.list_collection_names()
        else:
            collection_names = db.list_collection_names()
            
        if collection_name not in collection_names:
            return FetchResult(
                status=True,
                data=[],
                message=f"Collection '{collection_name}' does not exist"
            )
        
        # Query collection
        cursor = collection.find(query)
        
        if isinstance(db, AsyncIOMotorDatabase):
            documents = await cursor.to_list(length=None)
        else:
            documents = list(cursor)
        
        # Convert ObjectId to string for JSON serialization
        for doc in documents:
            if "_id" in doc and isinstance(doc["_id"], ObjectId):
                doc["_id"] = str(doc["_id"])
        
        return FetchResult(
            status=True,
            data=documents,
            message=f"Found {len(documents)} document(s)"
        )
        
    except Exception as e:
        logger.error(f"Error fetching from collection '{collection_name}': {str(e)}")
        return FetchResult(
            status=False,
            data=[],
            message=f"Error: {str(e)}"
        )
