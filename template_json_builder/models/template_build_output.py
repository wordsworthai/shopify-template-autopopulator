"""
Pydantic models for template build output.
"""
from typing import Dict, List, Any

from pydantic import BaseModel


class SectionCompilerDeps(BaseModel):
    """Dependencies needed to compile a section."""

    template_json_for_compiler: Dict[str, Any]
    css_js_assets_path: str
    snippets_for_compiler: Dict[str, str]
    file_asset_base_url: str
    parsed_file_asset_url_mapping: Dict[str, Any]


class SectionBuildData(BaseModel):
    """Per-section data keyed by schema_section_id."""

    compiler_deps: SectionCompilerDeps
    section_mapping: Dict[str, Any]
    editor_field_visibility: Dict[str, Any]
    code_generation_config: Dict[str, Any]


class TemplateBuildOutput(BaseModel):
    """Output of building template versions from production sections."""

    sections: Dict[str, SectionBuildData]
    enabled_section_ids: List[str]
    section_id_list: List[str]
    
