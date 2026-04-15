"""
API for fetching and updating section metadata fields: device_specific_media_metadata,
parent_rows, and section_ai_signals.
"""
from typing import Optional, Dict, Any, List, Union
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId

from template_json_builder.db.queries import (
    fetch_prod_section_documents,
    SECTION_REPO_SECTION_METADATA_COLLECTION,
)


def _get_section_metadata_field(
    raw_docs: Optional[Dict[str, Any]], field: str
) -> Optional[Any]:
    """Extract a top-level field from section_metadata."""
    if not raw_docs:
        return None
    section_metadata = raw_docs.get("section_metadata") or {}
    return section_metadata.get(field)


async def _update_section_metadata_field(
    section_id: str,
    field: str,
    value: Union[Dict[str, Any], List[Dict[str, Any]]],
    db: AsyncIOMotorDatabase,
) -> bool:
    """Update a top-level field in section_metadata."""
    collection = db[SECTION_REPO_SECTION_METADATA_COLLECTION]
    try:
        result = await collection.update_one(
            {"_id": ObjectId(section_id)},
            {"$set": {field: value}},
        )
    except Exception:
        return False
    return result.modified_count > 0


# --- device_specific_media_metadata ---


async def get_device_specific_media_metadata(
    section_id: str,
    db: AsyncIOMotorDatabase,
) -> Optional[Dict[str, Any]]:
    """
    Fetch device_specific_media_metadata for a section.

    Structure: { desktop: {...}, mobile: {...} }.
    """
    raw_docs = await fetch_prod_section_documents(section_id=section_id, db=db)
    return _get_section_metadata_field(raw_docs, "device_specific_media_metadata")


async def update_device_specific_media_metadata(
    section_id: str,
    device_specific_media_metadata: Dict[str, Any],
    db: AsyncIOMotorDatabase,
) -> bool:
    """Save device_specific_media_metadata back to section metadata."""
    return await _update_section_metadata_field(
        section_id, "device_specific_media_metadata", device_specific_media_metadata, db
    )


# --- parent_rows ---


async def get_parent_rows(
    section_id: str,
    db: AsyncIOMotorDatabase,
) -> Optional[List[Dict[str, Any]]]:
    """
    Fetch parent_rows for a section.

    Structure: list of { element_type, element_id, block_type, parent_element_id, parent_block_type }.
    """
    raw_docs = await fetch_prod_section_documents(section_id=section_id, db=db)
    return _get_section_metadata_field(raw_docs, "parent_rows")


async def update_parent_rows(
    section_id: str,
    parent_rows: List[Dict[str, Any]],
    db: AsyncIOMotorDatabase,
) -> bool:
    """Save parent_rows back to section metadata."""
    return await _update_section_metadata_field(
        section_id, "parent_rows", parent_rows, db
    )


# --- section_ai_signals ---


async def get_section_ai_signals(
    section_id: str,
    db: AsyncIOMotorDatabase,
) -> Optional[Dict[str, Any]]:
    """
    Fetch section_ai_signals for a section.

    Structure: { content_description, styling_description, section_layout_description }.
    """
    raw_docs = await fetch_prod_section_documents(section_id=section_id, db=db)
    return _get_section_metadata_field(raw_docs, "section_ai_signals")


async def update_section_ai_signals(
    section_id: str,
    section_ai_signals: Dict[str, Any],
    db: AsyncIOMotorDatabase,
) -> bool:
    """Save section_ai_signals back to section metadata."""
    return await _update_section_metadata_field(
        section_id, "section_ai_signals", section_ai_signals, db
    )


# --- section_code_generation_config (regenerate from schema + element level properties) ---


async def regenerate_section_code_generation_config(
    section_id: str,
    db: AsyncIOMotorDatabase,
) -> bool:
    """
    Regenerate section_code_generation_config from schema and element level properties, then save to metadata.

    Looks up schema via get_schema_for_section, fetches element level properties from DB,
    creates SectionData via create_section_code_generation_config, and updates
    section_code_generation_config in section_metadata.

    Args:
        section_id: Section ID (ObjectId string) - the section metadata _id.
        db: MongoDB database instance (should be SECTION_REPO_PROD_DB).

    Returns:
        True if the metadata was updated, False otherwise.
    """
    from template_json_builder.code_generator.api_utils.wwai_schema import get_schema_for_section
    from template_json_builder.code_generator.api_utils.boilerplate_code_generation import (
        create_section_code_generation_config,
    )

    schema_data = await get_schema_for_section(section_id=section_id, db=db)
    if not schema_data or "schema" not in schema_data:
        return False

    try:
        section_data, _ = await create_section_code_generation_config(
            schema_data=schema_data, db=db
        )
    except ValueError:
        return False

    config_dict = section_data.model_dump() if hasattr(section_data, "model_dump") else section_data
    return await _update_section_metadata_field(
        section_id, "section_code_generation_config", config_dict, db
    )