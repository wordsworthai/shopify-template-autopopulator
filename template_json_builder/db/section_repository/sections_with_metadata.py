"""
Section + metadata join queries.

Fetches sections with joined metadata via MongoDB aggregation.
"""
from typing import Dict, Any, Optional, List
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.database import Database

from template_json_builder.db.section_repository.core import (
    DEFAULT_QUERY_FILTER,
    _build_sections_with_metadata_pipeline,
    _get_sections_collection,
)


async def fetch_sections_with_metadata(
    db: AsyncIOMotorDatabase,
    query_filter: Optional[Dict[str, Any]] = None,
    require_section_layout_description: bool = True,
) -> List[Dict[str, Any]]:
    """
    Fetch sections with metadata using MongoDB aggregation.

    Joins sections + section_metadata on _id.
    merges metadata fields into the section document.

    Args:
        db: MongoDB database instance (async)
        query_filter: Filter for sections (default: {"status": "ACTIVE"})
        require_section_layout_description: Only return sections with section_layout_description

    Returns:
        List of merged section documents
    """
    filters = query_filter if query_filter is not None else DEFAULT_QUERY_FILTER
    pipeline = _build_sections_with_metadata_pipeline(
        query_filter=filters,
        require_section_layout_description=require_section_layout_description,
    )
    collection = _get_sections_collection(db)
    cursor = collection.aggregate(pipeline)
    documents = await cursor.to_list(length=None)
    return documents


def fetch_sections_with_metadata_sync(
    db: Database,
    query_filter: Optional[Dict[str, Any]] = None,
    require_section_layout_description: bool = True,
) -> List[Dict[str, Any]]:
    """Sync version for consumers using pymongo Database."""
    filters = query_filter if query_filter is not None else DEFAULT_QUERY_FILTER
    pipeline = _build_sections_with_metadata_pipeline(
        query_filter=filters,
        require_section_layout_description=require_section_layout_description,
    )
    collection = _get_sections_collection(db)
    return list(collection.aggregate(pipeline))
