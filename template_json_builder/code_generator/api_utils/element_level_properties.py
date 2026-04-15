"""
API utilities for ingesting and reading element level properties from Google Sheets and MongoDB.
"""
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from motor.motor_asyncio import AsyncIOMotorDatabase

from template_json_builder.code_generator.sheet_utils import elp_sheet_utils
from template_json_builder.db.queries import ELEMENT_LEVEL_PROPERTIES_COLLECTION


ELP_SHEET_ID = "1LVa8fJlP4eBAVYq2kF5frUJbgK-hLZLD6z-DLZNsk2E"
ELP_WORKSHEET_NAME = "CORE_ELEMENTS"
ELP_DOCUMENT_ID = "CORE_ELEMENTS"


async def ingest_element_level_properties(
    db: AsyncIOMotorDatabase,
    *,
    sheet_id: str = ELP_SHEET_ID,
    worksheet_name: str = ELP_WORKSHEET_NAME,
) -> List[Dict[str, Any]]:
    """
    Ingest element level properties from the Google Sheet and write to MongoDB.

    Runs extract_and_process_sheets (same logic as boilerplate_dev.ipynb) and upserts
    the result into the element_level_properties collection. Overwrites the existing
    document for the same worksheet (no versioning - same version is replaced).

    Args:
        db: MongoDB database instance (should be SECTION_REPO_PROD_DB).
        sheet_id: Google Sheet ID. Defaults to ELP_SHEET_ID.
        worksheet_name: Worksheet name (e.g. "CORE_ELEMENTS"). Defaults to ELP_WORKSHEET_NAME.

    Returns:
        The ingested data (list of dicts from the sheet).
    """
    data = elp_sheet_utils.extract_and_process_sheets(sheet_id, worksheet_name)

    doc = {
        "_id": ELP_DOCUMENT_ID,
        "worksheet_name": worksheet_name,
        "data": data,
        "updated_at": datetime.now(timezone.utc),
    }

    collection = db[ELEMENT_LEVEL_PROPERTIES_COLLECTION]
    await collection.replace_one(
        {"_id": ELP_DOCUMENT_ID},
        doc,
        upsert=True,
    )

    return data


async def read_element_level_properties(
    db: AsyncIOMotorDatabase,
    *,
    document_id: str = ELP_DOCUMENT_ID,
) -> Optional[List[Dict[str, Any]]]:
    """
    Read element level properties from MongoDB.

    Args:
        db: MongoDB database instance (should be SECTION_REPO_PROD_DB).
        document_id: Document _id to read. Defaults to ELP_DOCUMENT_ID ("CORE_ELEMENTS").

    Returns:
        The data list (list of dicts), or None if not found.
    """
    collection = db[ELEMENT_LEVEL_PROPERTIES_COLLECTION]
    doc = await collection.find_one({"_id": document_id})
    if not doc:
        return None
    return doc.get("data")
