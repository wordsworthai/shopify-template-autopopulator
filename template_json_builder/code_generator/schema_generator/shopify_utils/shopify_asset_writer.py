"""Shopify asset writer models for template output."""
from typing import Dict, List, Any, Optional, Union
from pydantic import BaseModel, Field

from template_json_builder.models.schema_and_code.shopify_section import Asset


class BundledSectionTemplateJSON(BaseModel):
    """Bundled section template JSON for writer."""
    section_index: int
    settings: Dict[str, Any]
    block_settings: Dict[str, Any]
    block_order: List[str]
    section_id: Optional[str] = None


class SectionJson(BaseModel):
    """Section JSON for template writer."""
    section_filename: str
    liquid_content: str
    css_files: Dict[str, Any] = {}
    js_files: Dict[str, Any] = {}
    snippets: Dict[str, Any] = {}
    values_json: Optional[BundledSectionTemplateJSON] = None


class Template(BaseModel):
    """Template model for writer."""
    template_filename: str
    section_list: List[SectionJson]
