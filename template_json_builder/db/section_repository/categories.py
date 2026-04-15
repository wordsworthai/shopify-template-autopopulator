"""
L0 category queries.

Get unique L0 categories and sections filtered by L0.
"""
from typing import Dict, Any, Optional, List
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.database import Database

from template_json_builder.db.section_repository.core import (
    DEFAULT_QUERY_FILTER,
    _build_sections_with_metadata_pipeline,
    _get_sections_collection,
)


def _get_l0_categories_pipeline(query_filter: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Build pipeline for get_unique_l0_categories."""
    pipeline = _build_sections_with_metadata_pipeline(
        query_filter=query_filter,
        require_section_layout_description=True,
        add_merged_fields=True,
    )
    pipeline.extend([
        {
            "$match": {
                "section_l0": {"$exists": True, "$ne": None, "$ne": ""}
            }
        },
        {"$group": {"_id": "$section_l0", "count": {"$sum": 1}}},
        {
            "$project": {
                "_id": 0,
                "l0_key": {
                    "$toLower": {
                        "$replaceAll": {
                            "input": {"$ifNull": ["$_id", ""]},
                            "find": " ",
                            "replacement": "_",
                        }
                    }
                },
                "name": "$_id",
                "count": 1,
                "original_l0": "$_id",
            }
        },
        {"$sort": {"name": 1}},
    ])
    return pipeline


async def get_unique_l0_categories(
    db: AsyncIOMotorDatabase,
    query_filter: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """
    Get unique L0 categories with counts.

    Uses aggregation to join sections + metadata, filter, and group by section_l0.

    Args:
        db: MongoDB database instance (async)
        query_filter: Filter for sections (default: {"status": "ACTIVE"})

    Returns:
        List of {l0_key, name, count, original_l0}
    """
    filters = query_filter if query_filter is not None else DEFAULT_QUERY_FILTER
    pipeline = _get_l0_categories_pipeline(query_filter=filters)
    collection = _get_sections_collection(db)
    cursor = collection.aggregate(pipeline)
    return await cursor.to_list(length=None)


def get_unique_l0_categories_sync(
    db: Database,
    query_filter: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """Sync version for consumers using pymongo Database."""
    filters = query_filter if query_filter is not None else DEFAULT_QUERY_FILTER
    pipeline = _get_l0_categories_pipeline(query_filter=filters)
    collection = _get_sections_collection(db)
    return list(collection.aggregate(pipeline))


async def get_sections_by_l0(
    db: AsyncIOMotorDatabase,
    l0_category: str,
    query_filter: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """
    Get sections filtered by L0 category with limited metadata.

    Merges metadata first, then filters by section_l0 (root is source of truth).

    Args:
        db: MongoDB database instance (async)
        l0_category: L0 value to filter by (e.g., "banner", "footer")
        query_filter: Additional filter (merged with default; do not include section_l0)

    Returns:
        List of section docs with _id, section_id, section_l0, section_l1, status, desktop_image_url
    """
    base_filters = DEFAULT_QUERY_FILTER.copy()
    if query_filter:
        base_filters.update(query_filter)

    pipeline = _build_sections_with_metadata_pipeline(
        query_filter=base_filters,
        require_section_layout_description=True,
        add_merged_fields=True,
        extra_match_after_add_fields={"section_l0": l0_category},
    )
    pipeline.append({
        "$project": {
            "_id": 1,
            "section_id": {"$toString": "$_id"},
            "section_l0": 1,
            "section_l1": 1,
            "status": 1,
            "desktop_image_url": 1,
        }
    })
    collection = _get_sections_collection(db)
    cursor = collection.aggregate(pipeline)
    return await cursor.to_list(length=None)


def get_sections_by_l0_sync(
    db: Database,
    l0_category: str,
    query_filter: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """Sync version for consumers using pymongo Database."""
    base_filters = DEFAULT_QUERY_FILTER.copy()
    if query_filter:
        base_filters.update(query_filter)

    pipeline = _build_sections_with_metadata_pipeline(
        query_filter=base_filters,
        require_section_layout_description=True,
        add_merged_fields=True,
        extra_match_after_add_fields={"section_l0": l0_category},
    )
    pipeline.append({
        "$project": {
            "_id": 1,
            "section_id": {"$toString": "$_id"},
            "section_l0": 1,
            "section_l1": 1,
            "status": 1,
            "desktop_image_url": 1,
        }
    })
    collection = _get_sections_collection(db)
    return list(collection.aggregate(pipeline))
