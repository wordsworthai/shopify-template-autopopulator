"""
Developer section queries.

Fetch sections by ID and convert to DeveloperSection model.
"""
from typing import Dict, Any, Optional
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.database import Database
from bson import ObjectId

from template_json_builder.db.section_repository.core import _get_sections_collection
from template_json_builder.models.section_management import DeveloperSection


def _section_doc_to_developer_section(section_doc: Dict[str, Any]) -> DeveloperSection:
    """Convert a raw section document to DeveloperSection."""
    return DeveloperSection(
        _id=section_doc["_id"],
        code_instance_id=section_doc.get("code_instance_id"),
        schema_instance_id=section_doc.get("schema_instance_id"),
        status=section_doc.get("status"),
        tag=section_doc.get("tag"),
        semantic_tags=section_doc.get("semantic_tags") or [],
        section_l0=section_doc.get("section_l0"),
        section_l1=section_doc.get("section_l1"),
        section_label=section_doc.get("section_label"),
        desktop_image_url=section_doc.get("desktop_image_url"),
        mobile_image_url=section_doc.get("mobile_image_url"),
    )


async def get_developer_section_by_id(
    db: AsyncIOMotorDatabase,
    section_id: str,
) -> Optional[DeveloperSection]:
    """
    Fetch a section by _id and return as DeveloperSection instance.

    Args:
        db: MongoDB database instance (async)
        section_id: Section ObjectId string

    Returns:
        DeveloperSection if found, None otherwise

    Raises:
        ValueError: If section_id is not a valid ObjectId
    """
    try:
        oid = ObjectId(section_id)
    except Exception:
        raise ValueError(f"Invalid section_id: {section_id}")
    collection = _get_sections_collection(db)
    section_doc = await collection.find_one({"_id": oid})
    if not section_doc:
        return None
    return _section_doc_to_developer_section(section_doc)


def get_developer_section_by_id_sync(
    db: Database,
    section_id: str,
) -> Optional[DeveloperSection]:
    """Sync version for consumers using pymongo Database."""
    try:
        oid = ObjectId(section_id)
    except Exception:
        raise ValueError(f"Invalid section_id: {section_id}")
    collection = _get_sections_collection(db)
    section_doc = collection.find_one({"_id": oid})
    if not section_doc:
        return None
    return _section_doc_to_developer_section(section_doc)
