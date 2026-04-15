"""
API for reading and writing section code versions in section_codeblocks.
"""
from typing import Optional, Dict, Any
from datetime import datetime, timezone
from motor.motor_asyncio import AsyncIOMotorDatabase

from template_json_builder.db.queries import (
    fetch_prod_section_documents,
    SECTION_REPO_SECTION_CODEBLOCKS_COLLECTION,
)
from bson import ObjectId


async def insert_code_version(
    section_id: str,
    section_mapping: Dict[str, Any],
    db: AsyncIOMotorDatabase,
) -> Optional[Dict[str, Any]]:
    """
    Add a new code version to section_codeblocks for a given section.

    Resolves section_id to the codeblock document (via code_instance_id) and appends
    section_mapping to the versions array. The section_mapping object typically has:
    definition, content, metadata, usage, reference_template_json, processed_section_custom_css.

    Args:
        section_id: Section ID (ObjectId string) - the section metadata _id.
        section_mapping: The version object to append. Structure: definition, content,
            metadata, usage, reference_template_json, (optional) processed_section_custom_css.
        db: MongoDB database instance (should be SECTION_REPO_PROD_DB).

    Returns:
        The inserted section_mapping dict (with updated_at added if not present),
        or None if section/codeblock not found.
    """
    raw_docs = await fetch_prod_section_documents(section_id=section_id, db=db)
    if not raw_docs:
        return None

    section_doc = raw_docs.get("developer_section")
    if not section_doc:
        return None

    code_instance_id = section_doc.get("code_instance_id")
    if not code_instance_id:
        return None

    # Optionally add updated_at if not present
    version_doc = dict(section_mapping)
    if "updated_at" not in version_doc:
        version_doc["updated_at"] = datetime.now(timezone.utc)

    codeblocks_collection = db[SECTION_REPO_SECTION_CODEBLOCKS_COLLECTION]
    result = await codeblocks_collection.update_one(
        {"_id": ObjectId(str(code_instance_id))},
        {"$push": {"versions": version_doc}},
    )

    if result.modified_count == 0:
        return None

    return version_doc
