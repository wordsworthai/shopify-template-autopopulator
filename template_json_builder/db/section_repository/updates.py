"""
Section update queries.

Update section status and semantic_tags.
"""
from typing import List
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.database import Database
from bson import ObjectId

from template_json_builder.db.section_repository.core import _get_sections_collection


async def update_section_status(
    db: AsyncIOMotorDatabase,
    section_id: str,
    status: str,
) -> int:
    """
    Update a section's status by _id.

    Args:
        db: MongoDB database instance (async)
        section_id: Section ObjectId string
        status: New status value

    Returns:
        modified_count (0 if not found, 1 if updated)

    Raises:
        ValueError: If section_id is not a valid ObjectId
    """
    try:
        oid = ObjectId(section_id)
    except Exception:
        raise ValueError(f"Invalid section_id: {section_id}")
    collection = _get_sections_collection(db)
    result = await collection.update_one(
        {"_id": oid},
        {"$set": {"status": status}},
    )
    return result.modified_count


def update_section_status_sync(
    db: Database,
    section_id: str,
    status: str,
) -> int:
    """Sync version for consumers using pymongo Database."""
    try:
        oid = ObjectId(section_id)
    except Exception:
        raise ValueError(f"Invalid section_id: {section_id}")
    collection = _get_sections_collection(db)
    result = collection.update_one(
        {"_id": oid},
        {"$set": {"status": status}},
    )
    return result.modified_count


async def update_section_semantic_tags(
    db: AsyncIOMotorDatabase,
    section_id: str,
    semantic_tags: List[str],
) -> int:
    """
    Update a section's semantic_tags by _id. Replaces the entire list.

    Args:
        db: MongoDB database instance (async)
        section_id: Section ObjectId string
        semantic_tags: New list of semantic tag strings

    Returns:
        modified_count (0 if not found, 1 if updated)

    Raises:
        ValueError: If section_id is not a valid ObjectId
    """
    try:
        oid = ObjectId(section_id)
    except Exception:
        raise ValueError(f"Invalid section_id: {section_id}")
    collection = _get_sections_collection(db)
    result = await collection.update_one(
        {"_id": oid},
        {"$set": {"semantic_tags": semantic_tags}},
    )
    return result.modified_count


def update_section_semantic_tags_sync(
    db: Database,
    section_id: str,
    semantic_tags: List[str],
) -> int:
    """Sync version for consumers using pymongo Database."""
    try:
        oid = ObjectId(section_id)
    except Exception:
        raise ValueError(f"Invalid section_id: {section_id}")
    collection = _get_sections_collection(db)
    result = collection.update_one(
        {"_id": oid},
        {"$set": {"semantic_tags": semantic_tags}},
    )
    return result.modified_count
