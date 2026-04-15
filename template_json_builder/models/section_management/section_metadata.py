from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ScreenshotResults(BaseModel):
    desktop_s3_url: Optional[str] = None
    mobile_s3_url: Optional[str] = None


class ParentRow(BaseModel):
    element_type: Optional[str] = None
    element_id: str
    block_type: Optional[str] = None
    # These can legitimately be missing (no visually significant parent, etc.)
    parent_element_id: Optional[str] = None
    parent_block_type: Optional[str] = None


class MediaShape(BaseModel):
    width: int
    height: int
    source: str


class BlockMedia(BaseModel):
    by_index: Dict[str, MediaShape]
    default_index: str


class DeviceSpecificMediaMetadata(BaseModel):
    # device -> element_id -> block_type -> BlockMedia
    desktop: Dict[str, Dict[str, BlockMedia]] = Field(default_factory=dict)
    mobile: Dict[str, Dict[str, BlockMedia]] = Field(default_factory=dict)


class IpsumLoremSectionMetadata(BaseModel):
    """
    Ipsum lorem metadata for section_repo_prod (SECTION_REPO_PROD_DB).
    Only screenshot_results, brand_url, and populated_template_json.
    """
    screenshot_results: ScreenshotResults
    brand_url: str
    populated_template_json: Optional[Dict[str, Any]] = None


class SectionMetadata(BaseModel):
    """
    Metadata model for section_repo_prod (SECTION_REPO_PROD_DB).
    Union of all metadata fields used by template_json_builder and section_repository.
    See docs/metadata-and-section-fields.md.
    """
    original_section_id: Optional[str] = None
    ipsum_lorem_metadata: Optional[IpsumLoremSectionMetadata] = None
    section_code_generation_config: Optional[Dict[str, Any]] = None
    device_specific_media_metadata: Optional[DeviceSpecificMediaMetadata] = None
    parent_rows: Optional[List[ParentRow]] = None
    generated_at: Optional[datetime] = None
    screenshot_results: Optional[ScreenshotResults] = None
    section_ai_signals: Optional[Dict[str, Any]] = None
