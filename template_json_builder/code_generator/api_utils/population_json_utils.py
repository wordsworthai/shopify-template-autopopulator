"""
API for reading and updating populated_template_json in section metadata.
"""
from typing import Optional, Dict, Any
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId

from template_json_builder.db.queries import (
    fetch_prod_section_documents,
    SECTION_REPO_SECTION_METADATA_COLLECTION,
)
from template_json_builder.code_generator.api_utils.boilerplate_code_generation import (
    boilerplate_code_generator,
)


async def get_populated_template_json(
    section_id: str,
    db: AsyncIOMotorDatabase,
) -> Optional[Dict[str, Any]]:
    """
    Fetch populated_template_json from section metadata for a given section_id.

    Uses fetch_prod_section_documents to resolve section_id. The populated_template_json
    lives at ipsum_lorem_metadata.populated_template_json (type, name, settings, blocks).

    Args:
        section_id: Section ID (ObjectId string) - the section metadata _id.
        db: MongoDB database instance (should be SECTION_REPO_PROD_DB).

    Returns:
        The populated_template_json dict, or None if not found.
    """
    raw_docs = await fetch_prod_section_documents(section_id=section_id, db=db)
    if not raw_docs:
        return None

    section_metadata = raw_docs.get("section_metadata") or {}
    ipsum = section_metadata.get("ipsum_lorem_metadata") or {}
    return ipsum.get("populated_template_json")


async def update_populated_template_json(
    section_id: str,
    populated_template_json: Dict[str, Any],
    db: AsyncIOMotorDatabase,
) -> bool:
    """
    Save populated_template_json back to section metadata.

    Updates ipsum_lorem_metadata.populated_template_json in section_metadata.
    Creates the nested path if it does not exist.

    Args:
        section_id: Section ID (ObjectId string) - the section metadata _id.
        populated_template_json: The updated object (type, name, settings, blocks).
        db: MongoDB database instance (should be SECTION_REPO_PROD_DB).

    Returns:
        True if the document was updated, False otherwise.
    """
    collection = db[SECTION_REPO_SECTION_METADATA_COLLECTION]
    try:
        result = await collection.update_one(
            {"_id": ObjectId(section_id)},
            {"$set": {"ipsum_lorem_metadata.populated_template_json": populated_template_json}},
        )
    except Exception:
        return False

    return result.modified_count > 0


async def get_reference_template_json_from_boilerplate(
    section_id: str,
    db: AsyncIOMotorDatabase,
) -> Optional[Dict[str, Any]]:
    """
    Generate boilerplate code for a section and return the reference_template_json from it.

    Calls boilerplate_code_generator(section_id, db) and extracts reference_template_json
    from the resulting Section. The reference_template_json contains section_id, section_index,
    section_type, settings (type, name, settings, blocks), and asset_mapping.

    Args:
        section_id: Section ID (ObjectId string) - the section metadata _id.
        db: MongoDB database instance (should be SECTION_REPO_PROD_DB).

    Returns:
        The reference_template_json as a dict, or None if generation fails.
    """
    try:
        section = await boilerplate_code_generator(section_id=section_id, db=db)
    except (ValueError, AssertionError):
        return None

    if not section or not section.reference_template_json:
        return None

    ref = section.reference_template_json
    return ref.model_dump() if hasattr(ref, "model_dump") else ref