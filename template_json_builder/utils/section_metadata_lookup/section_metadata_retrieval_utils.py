"""
Utility functions to extract and transform section metadata.
"""
from typing import Dict, Any, Optional, List
from datetime import datetime

from template_json_builder.models.section_management import SectionMetadata


def get_section_image_metadata_from_section_metadata(
    section_metadata: SectionMetadata,
    schema_section_id: str,
) -> Dict[str, Any]:
    """
    Args:
        section_metadata: The section metadata to retrieve image metadata from
        schema_section_id: The section ID to use as the key, as used in schema / template json.

    Returns:
        Dictionary containing device-specific media metadata with 'desktop' and 'mobile' keys
    """
    device_specific_media_metadata = section_metadata.device_specific_media_metadata
    assert device_specific_media_metadata

    # Serialize to plain dicts - ImageDimensionsProvider expects dicts with .get(), not Pydantic models
    dumped = device_specific_media_metadata.model_dump()
    metadata = {"desktop": {}, "mobile": {}}
    if dumped.get("desktop"):
        metadata["desktop"][schema_section_id] = dumped["desktop"]
    if dumped.get("mobile"):
        metadata["mobile"][schema_section_id] = dumped["mobile"]
    return metadata



def get_section_parent_metadata_from_section_metadata(
    section_metadata: SectionMetadata,
    schema_section_id: str,
) -> List[Dict[str, Any]]:
    """
    Retrieve parent metadata (parent_rows) for a given section.

    Args:
        section_metadata: The section metadata to retrieve parent metadata from
        schema_section_id: The section ID to use as the key, as used in schema / template json.
    """
    parent_rows = section_metadata.parent_rows
    assert parent_rows

    return [
        {"section_id": schema_section_id, **row.model_dump()}
        for row in parent_rows
    ]    


def get_section_description_metadata_from_section_metadata(
    section_metadata: SectionMetadata,
    schema_section_id: str,
    section_l0: Optional[str] = None,
    section_l1: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Retrieve section description metadata from section metadata.

    Args:
        section_metadata: The section metadata to retrieve section description metadata from
        schema_section_id: The section ID to use as the key, as used in schema / template json.
        section_l0: Section L0 category (from sections collection). Replaces section_info.section_l0.
        section_l1: Section L1 category (from sections collection). Replaces section_info.section_l1.
    """
    generated_at = section_metadata.generated_at
    if generated_at:
        generated_at_str = generated_at.isoformat() + "Z" if isinstance(generated_at, datetime) else str(generated_at)
    else:
        generated_at_str = datetime.utcnow().isoformat() + "Z"

    section_l0 = section_l0 or ""
    section_l1 = section_l1 or ""

    screenshot_results = section_metadata.screenshot_results
    screenshot_url_desktop = (screenshot_results.desktop_s3_url or "") if screenshot_results else ""

    section_ai_signals = section_metadata.section_ai_signals or {}
    content_description = section_ai_signals.get("content_description", "")
    styling_description = section_ai_signals.get("styling_description", "")
    section_layout_description = section_ai_signals.get("section_layout_description", "")
    assert content_description, f"Content description not found for section_id: {schema_section_id}"
    assert styling_description, f"Styling description not found for section_id: {schema_section_id}"
    assert section_layout_description, f"Section layout description not found for section_id: {schema_section_id}"

    section_entry = {
        "template_name": "NA",
        "dev_task_id": "NA",
        "section_index": str(1),
        "section_id": schema_section_id,
        "screenshot_url_desktop": screenshot_url_desktop,
        "L0": section_l0,
        "L1": section_l1,
        "section_description_content": content_description,
        "section_description_styling": styling_description,
        "section_description_layout": section_layout_description,
        "copy_positioning": "",
        "required_providers_content": [],
        "required_providers_media": []
    }
    
    return {
        "schema": "section_metadata_v1",
        "generated_at": generated_at_str,
        "sections": {
            schema_section_id: section_entry
        }
    }