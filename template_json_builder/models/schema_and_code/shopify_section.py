"""
Shopify Section models for template compilation.
Copied from bundle_pipeline_pkg.wwai_dataclasses.shopify to maintain independence.
"""
from typing import Dict, Optional, Any, List
from pydantic import BaseModel


class AssetMapping(BaseModel):
    """Mapping of assets for section template JSON."""
    images: Dict[str, Any] = {}
    videos: Dict[str, Any] = {}
    products: Dict[str, Any] = {}


class SectionTemplateJSON(BaseModel):
    """Section template JSON for reference."""
    section_id: str
    section_index: int
    section_type: str
    settings: Dict[str, Any]
    asset_mapping: AssetMapping


class Asset(BaseModel):
    """Represents a CSS/JS asset file."""
    key: str
    content_type: str
    value: str
    public_url: Optional[str] = None


class SectionDefinition(BaseModel):
    """Section definition metadata."""
    shop_url: str
    theme_id: str
    section_name: str
    section_filename: str  # Filename of the Liquid section


class SectionMetadata(BaseModel):
    """Section metadata."""
    screenshot_url: str
    description: str
    section_type_l1: str  # Main category, e.g., 'product_page'
    section_subtype_l2: str  # Subcategory, e.g., 'product_list'


class SectionContent(BaseModel):
    """Section content including liquid code and assets."""
    liquid_file_content: str
    liquid_schema: Dict[str, Any] = {}
    css_files: Dict[str, Asset] = {}
    js_files: Dict[str, Asset] = {}
    snippets: Dict[str, Asset] = {}
    section_custom_css: List[str] = []


class SectionUsage(BaseModel):
    """Section usage information."""
    theme_id: str
    store_url: str
    template_filepath: str
    section_id: str
    section_index: int  # The index/position of the section in the template JSON
    shopify_page_url: str = ""  # The url for the page, where the section is referenced.


class Section(BaseModel):
    """Complete section model."""
    definition: SectionDefinition
    content: SectionContent
    metadata: Optional[SectionMetadata] = None
    usage: Optional[SectionUsage] = None
    reference_template_json: Optional[SectionTemplateJSON] = None
    processed_section_custom_css: Optional[str] = None
