"""
API for fetching section details (DeveloperSection display fields).
"""
from typing import Optional, Dict, Any
from motor.motor_asyncio import AsyncIOMotorDatabase

from template_json_builder.db.queries import fetch_prod_section_documents

_SECTION_DETAIL_FIELDS = (
    "section_l0",
    "section_l1",
    "section_label",
    "desktop_image_url",
    "mobile_image_url",
)


async def get_section_details(
    section_id: str,
    db: AsyncIOMotorDatabase,
) -> Optional[Dict[str, Any]]:
    """
    Fetch section details for a given section_id.

    Returns the DeveloperSection display fields: section_l0, section_l1, section_label,
    desktop_image_url, mobile_image_url.

    Args:
        section_id: Section ID (ObjectId string) - the section metadata _id.
        db: MongoDB database instance (should be SECTION_REPO_PROD_DB).

    Returns:
        Dict with keys section_l0, section_l1, section_label, desktop_image_url,
        mobile_image_url. None if section not found.
    """
    raw_docs = await fetch_prod_section_documents(section_id=section_id, db=db)
    if not raw_docs:
        return None

    section_doc = raw_docs.get("developer_section")
    if not section_doc:
        return None

    return {
        k: section_doc.get(k)
        for k in _SECTION_DETAIL_FIELDS
    }
