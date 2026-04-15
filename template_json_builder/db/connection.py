"""
MongoDB connection utilities for production database.
"""
from typing import Dict
from pymongo import MongoClient
from motor.motor_asyncio import AsyncIOMotorClient

# Cache for MongoDB clients by URI
_MONGO_CLIENT_URI_CACHE: Dict[str, MongoClient] = {}
_ASYNC_MONGO_CLIENT_URI_CACHE: Dict[str, AsyncIOMotorClient] = {}


def get_mongo_client_from_uri(connection_string: str) -> MongoClient:
    """
    Get (and cache) MongoDB client from connection string.
    
    For URI-based connections, we may call this function many times within a single process.
    Creating a new MongoClient each time is unnecessary; a single shared client per-URI is safe
    and allows the driver to efficiently manage its internal connection pool.
    
    Args:
        connection_string: MongoDB connection URI string
    
    Returns:
        Cached MongoClient instance for the given URI
    """
    if connection_string in _MONGO_CLIENT_URI_CACHE:
        return _MONGO_CLIENT_URI_CACHE[connection_string]
    
    try:
        client = MongoClient(connection_string)
        _MONGO_CLIENT_URI_CACHE[connection_string] = client
        return client
    except Exception as e:
        raise Exception(f"Failed to connect to MongoDB: {str(e)}")


def get_async_mongo_client_from_uri(connection_string: str) -> AsyncIOMotorClient:
    """
    Get (and cache) AsyncIOMotorClient from connection string.
    
    Args:
        connection_string: MongoDB connection URI string
    
    Returns:
        Cached AsyncIOMotorClient instance for the given URI
    """
    if connection_string in _ASYNC_MONGO_CLIENT_URI_CACHE:
        return _ASYNC_MONGO_CLIENT_URI_CACHE[connection_string]
    
    try:
        client = AsyncIOMotorClient(connection_string)
        _ASYNC_MONGO_CLIENT_URI_CACHE[connection_string] = client
        return client
    except Exception as e:
        raise Exception(f"Failed to connect to MongoDB (Async): {str(e)}")

