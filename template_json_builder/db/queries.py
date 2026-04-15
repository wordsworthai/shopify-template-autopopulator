"""
Database queries for fetching production section documents.
"""
from typing import Dict, Any, Optional
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId

# Source database (developer_hub_prod) collection constants - used by migration script
DEVELOPER_HUB_PROD_SECTIONS_COLLECTION = "developer_hub_prod_sections"
DEVELOPER_HUB_PROD_CODEBLOCKS_COLLECTION = "developer_hub_prod_codeblocks"
DEVELOPER_HUB_PROD_SECTION_SCHEMAS_COLLECTION = "developer_hub_prod_section_schemas"
DEVELOPER_HUB_PROD_METADATA_COLLECTION = "developer_hub_prod_metadata"

# Section repo (section_repo_prod) database and collection constants
# Change SECTION_REPO_PROD_DB in one place to switch the production section repo database
SECTION_REPO_PROD_DB = "section_repo_prod"
DEVELOPER_HUB_PROD_SLIM_DB = SECTION_REPO_PROD_DB  # Alias for backwards compatibility

SECTION_REPO_SECTIONS_COLLECTION = "sections"
SECTION_REPO_SECTION_METADATA_COLLECTION = "section_metadata"
SECTION_REPO_SECTION_SCHEMAS_COLLECTION = "section_schemas"
SECTION_REPO_SECTION_CODEBLOCKS_COLLECTION = "section_codeblocks"
SECTION_REPO_ELEMENT_FIELD_VISIBILITY_COLLECTION = "section_element_field_visibility"
S3_ASSET_CHECKSUMS_COLLECTION = "s3_asset_checksums"
ELEMENT_LEVEL_PROPERTIES_COLLECTION = "element_level_properties"


async def fetch_prod_section_documents(
    section_id: str,
    db: AsyncIOMotorDatabase,
) -> Optional[Dict[str, Any]]:
    """
    Fetch production section documents from section_repo_prod (SECTION_REPO_PROD_DB).

    Reads from sections, section_metadata, section_codeblocks, section_schemas.

    Args:
        section_id: Prod section ID (ObjectId string) to fetch documents for
        db: MongoDB database instance (should be SECTION_REPO_PROD_DB)

    Returns:
        Dictionary with section documents, or None if not found
    """
    metadata_collection = db[SECTION_REPO_SECTION_METADATA_COLLECTION]
    try:
        metadata_doc = await metadata_collection.find_one({"_id": ObjectId(section_id)})
    except Exception:
        metadata_doc = None

    if not metadata_doc:
        return None

    prod_section_id = metadata_doc["_id"]
    original_section_id = metadata_doc.get("original_section_id", section_id)

    sections_collection = db[SECTION_REPO_SECTIONS_COLLECTION]
    section_doc = await sections_collection.find_one({"_id": prod_section_id})

    if not section_doc:
        return None

    code_instance_id = section_doc.get("code_instance_id")
    schema_instance_id = section_doc.get("schema_instance_id")
    if not code_instance_id or not schema_instance_id:
        return None

    codeblocks_collection = db[SECTION_REPO_SECTION_CODEBLOCKS_COLLECTION]
    codeblock_doc = await codeblocks_collection.find_one({"_id": code_instance_id})

    schemas_collection = db[SECTION_REPO_SECTION_SCHEMAS_COLLECTION]
    schema_doc = await schemas_collection.find_one({"_id": schema_instance_id})

    section_metadata_doc = {
        k: v
        for k, v in metadata_doc.items()
        if k not in ["_id"]
    }
    section_metadata_doc["original_section_id"] = original_section_id

    if not all([codeblock_doc, schema_doc]):
        return None

    return {
        "developer_section": section_doc,
        "code_block": codeblock_doc,
        "section_schema": schema_doc,
        "section_metadata": section_metadata_doc,
        "original_section_id": original_section_id,
    }


async def diagnose_section_not_found(
    section_id: str,
    db: AsyncIOMotorDatabase,
) -> str:
    """
    Diagnose why a section is not found. Returns a human-readable reason.
    Use when fetch_prod_section_documents returns None.
    Expects db to be SECTION_REPO_PROD_DB.
    """
    try:
        oid = ObjectId(section_id)
    except Exception:
        return f"Invalid section_id format (expected 24-char ObjectId hex): {section_id}"

    metadata_doc = await db[SECTION_REPO_SECTION_METADATA_COLLECTION].find_one({"_id": oid})
    if not metadata_doc:
        return f"Metadata not found for _id={section_id}. Check {SECTION_REPO_SECTION_METADATA_COLLECTION}. Ensure migration was run."

    section_doc = await db[SECTION_REPO_SECTIONS_COLLECTION].find_one({"_id": oid})
    if not section_doc:
        return f"Section not found for _id={section_id}. Check {SECTION_REPO_SECTIONS_COLLECTION}."

    code_instance_id = section_doc.get("code_instance_id")
    schema_instance_id = section_doc.get("schema_instance_id")
    if not code_instance_id or not schema_instance_id:
        return f"Section {section_id} missing code_instance_id or schema_instance_id."

    codeblock_doc = await db[SECTION_REPO_SECTION_CODEBLOCKS_COLLECTION].find_one({"_id": code_instance_id})
    if not codeblock_doc:
        return f"Codeblock not found for code_instance_id={code_instance_id} (section {section_id})."

    schema_doc = await db[SECTION_REPO_SECTION_SCHEMAS_COLLECTION].find_one({"_id": schema_instance_id})
    if not schema_doc:
        return f"Section schema not found for schema_instance_id={schema_instance_id} (section {section_id})."

    return "All documents found - unexpected. fetch_prod_section_documents should have returned data."

