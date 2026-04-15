"""
Distinct value queries.

Get unique tag, status, and semantic_tags values from sections.
"""
from typing import Dict, Any, Optional, List
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.database import Database

from template_json_builder.db.section_repository.core import _get_sections_collection


async def get_distinct_tags(
    db: AsyncIOMotorDatabase,
    query_filter: Optional[Dict[str, Any]] = None,
) -> List[str]:
    """
    Get distinct tag values from the sections collection.

    Args:
        db: MongoDB database instance (async)
        query_filter: Filter for sections (default: {})

    Returns:
        Sorted list of distinct tag values
    """
    filters = query_filter if query_filter is not None else {}
    collection = _get_sections_collection(db)
    values = await collection.distinct("tag", filters)
    return sorted(v for v in values if v is not None and v != "")


def get_distinct_tags_sync(
    db: Database,
    query_filter: Optional[Dict[str, Any]] = None,
) -> List[str]:
    """Sync version for consumers using pymongo Database."""
    filters = query_filter if query_filter is not None else {}
    collection = _get_sections_collection(db)
    values = collection.distinct("tag", filters)
    return sorted(v for v in values if v is not None and v != "")


async def get_distinct_statuses(
    db: AsyncIOMotorDatabase,
    query_filter: Optional[Dict[str, Any]] = None,
) -> List[str]:
    """
    Get distinct status values from the sections collection.

    Args:
        db: MongoDB database instance (async)
        query_filter: Filter for sections (default: {})

    Returns:
        Sorted list of distinct status values
    """
    filters = query_filter if query_filter is not None else {}
    collection = _get_sections_collection(db)
    values = await collection.distinct("status", filters)
    return sorted(v for v in values if v is not None and v != "")


def get_distinct_statuses_sync(
    db: Database,
    query_filter: Optional[Dict[str, Any]] = None,
) -> List[str]:
    """Sync version for consumers using pymongo Database."""
    filters = query_filter if query_filter is not None else {}
    collection = _get_sections_collection(db)
    values = collection.distinct("status", filters)
    return sorted(v for v in values if v is not None and v != "")


async def get_distinct_semantic_tags(
    db: AsyncIOMotorDatabase,
    query_filter: Optional[Dict[str, Any]] = None,
) -> List[str]:
    """
    Get distinct semantic tag values from the sections collection.

    Flattens semantic_tags arrays across all matching sections and returns unique values.

    Args:
        db: MongoDB database instance (async)
        query_filter: Filter for sections (default: {})

    Returns:
        Sorted list of distinct semantic tag values
    """
    filters = query_filter if query_filter is not None else {}
    collection = _get_sections_collection(db)
    values = await collection.distinct("semantic_tags", filters)
    return sorted(v for v in values if v is not None and v != "")


def get_distinct_semantic_tags_sync(
    db: Database,
    query_filter: Optional[Dict[str, Any]] = None,
) -> List[str]:
    """Sync version for consumers using pymongo Database."""
    filters = query_filter if query_filter is not None else {}
    collection = _get_sections_collection(db)
    values = collection.distinct("semantic_tags", filters)
    return sorted(v for v in values if v is not None and v != "")
