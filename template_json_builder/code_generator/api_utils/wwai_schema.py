"""
Utilities for reading and writing section schema from SectionSchema documents.
Returns the most recent version's schema_data for a given section.
"""
from typing import Optional, Dict, Any
from datetime import datetime, timezone
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from template_json_builder.db.queries import (
    fetch_prod_section_documents,
    SECTION_REPO_SECTION_SCHEMAS_COLLECTION,
)


def get_latest_schema_from_section_schema(section_schema_doc: Any) -> Optional[Dict[str, Any]]:
    """
    Extract the schema_data from the most recent entry in the versions array.

    Sorts versions by created_at descending and returns the schema_data of the first (most recent) entry.

    Args:
        section_schema_doc: SectionSchema document - dict or SectionSchema dataclass with 'versions' array.
            Each version entry has: version, label, created_at, schema_data.

    Returns:
        The schema_data dict from the most recent version, or None if no versions exist.
    """
    if hasattr(section_schema_doc, "to_dict"):
        section_schema_doc = section_schema_doc.to_dict()
    elif hasattr(section_schema_doc, "versions"):
        section_schema_doc = {"versions": section_schema_doc.versions}
    versions = section_schema_doc.get("versions") or []
    if not versions:
        return None

    def _parse_created_at(v: dict) -> datetime:
        raw = v.get("created_at")
        if isinstance(raw, datetime):
            return raw
        if isinstance(raw, str):
            try:
                return datetime.fromisoformat(raw.replace("Z", "+00:00"))
            except ValueError:
                return datetime.min
        return datetime.min

    sorted_versions = sorted(
        versions,
        key=_parse_created_at,
        reverse=True,
    )
    latest = sorted_versions[0]
    return latest.get("schema_data")


async def get_schema_for_section(
    section_id: str,
    db: AsyncIOMotorDatabase,
) -> Optional[Dict[str, Any]]:
    """
    Fetch the section schema document for a given section_id and return the most recent schema.

    Uses fetch_prod_section_documents to resolve section_id -> schema_instance_id -> schema doc,
    then extracts the latest version's schema_data.

    Args:
        section_id: Section ID (ObjectId string) - the section metadata _id.
        db: MongoDB database instance (should be SECTION_REPO_PROD_DB).

    Returns:
        The schema_data dict from the most recent version, or None if section/schema not found.
    """
    raw_docs = await fetch_prod_section_documents(section_id=section_id, db=db)
    if not raw_docs:
        return None

    schema_doc = raw_docs.get("section_schema")
    if not schema_doc:
        return None

    return get_latest_schema_from_section_schema(schema_doc)


async def insert_schema_version(
    section_id: str,
    schema_data: Dict[str, Any],
    db: AsyncIOMotorDatabase,
    *,
    label: str = "user",
) -> Optional[Dict[str, Any]]:
    """
    Insert a new schema version for a given section.

    Resolves section_id to the schema document, computes the next version number,
    and appends a new entry to the versions array with schema_data, label, and created_at.

    Args:
        section_id: Section ID (ObjectId string) - the section metadata _id.
        schema_data: The schema data to insert (e.g. dict with "schema" array of elements).
        db: MongoDB database instance (should be SECTION_REPO_PROD_DB).
        label: Version label (e.g. "user", "system"). Defaults to "user".

    Returns:
        The newly inserted version dict (version, label, created_at, schema_data),
        or None if section/schema document not found.
    """
    raw_docs = await fetch_prod_section_documents(section_id=section_id, db=db)
    if not raw_docs:
        return None

    schema_doc = raw_docs.get("section_schema")
    if not schema_doc:
        return None

    schema_instance_id = schema_doc.get("_id")
    if not schema_instance_id:
        return None

    versions = schema_doc.get("versions") or []
    max_version = max((v.get("version", 0) for v in versions), default=0)
    next_version = max_version + 1

    new_version = {
        "version": next_version,
        "label": label,
        "created_at": datetime.now(timezone.utc),
        "schema_data": schema_data,
    }

    schemas_collection = db[SECTION_REPO_SECTION_SCHEMAS_COLLECTION]
    result = await schemas_collection.update_one(
        {"_id": ObjectId(str(schema_instance_id))},
        {"$push": {"versions": new_version}},
    )

    if result.modified_count == 0:
        return None

    return new_version
