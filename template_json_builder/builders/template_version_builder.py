"""
Template version builder for creating template JSON from production sections.
"""
from typing import Dict, List, Optional, Any, Tuple
from motor.motor_asyncio import AsyncIOMotorDatabase
from datetime import datetime

from template_json_builder.models.schema_and_code.shopify_section import Section
from template_json_builder.models.template_build_output import (
    SectionBuildData,
    SectionCompilerDeps,
    TemplateBuildOutput,
)
from template_json_builder.models.section_management import ProdSectionDocuments
from template_json_builder.utils.upload_css_js_assets import batch_get_assets_path_for_sections
from template_json_builder.builders import editor_field_visibility_utils
from template_json_builder.parsers.prod_section_parser import get_prod_section_documents
from template_json_builder.db.queries import (
    diagnose_section_not_found,
    SECTION_REPO_ELEMENT_FIELD_VISIBILITY_COLLECTION,
)

import logging
logger = logging.getLogger(__name__)


def _get_default_font_snippet() -> str:
    """Return the default font snippet content when main_local-font.liquid is missing."""
    return """
@font-face {
font-family: 'DummyFont';
src: url('{{ "dummy-font.woff2" | asset_url }}') format('woff2'),
    url('{{ "dummy-font.woff" | asset_url }}') format('woff');
font-weight: normal;
font-style: normal;
}
"""


async def _fetch_unique_sections(
    section_id_list: List[str],
    db: AsyncIOMotorDatabase,
) -> Dict[str, ProdSectionDocuments]:
    """
    Fetch unique sections from MongoDB.

    Expects db to be SECTION_REPO_PROD_DB.

    Args:
        section_id_list: List of prod section IDs (ObjectId strings, can contain duplicates)
        db: MongoDB database instance (SECTION_REPO_PROD_DB)

    Returns:
        Dictionary mapping section_id -> ProdSectionDocuments
    """
    unique_section_ids = list(set(section_id_list))
    sections = {}

    for section_id in unique_section_ids:
        prod_section = await get_prod_section_documents(section_id=section_id, db=db)
        if prod_section is None:
            reason = await diagnose_section_not_found(section_id, db)
            raise ValueError(f"Section not found: {section_id}. {reason}")
        sections[section_id] = prod_section

    return sections


def _extract_section_from_code_block(
    code_block,
    section_id: str
) -> Section:
    """
    Extract Section object from code_block.versions[-1].
    
    Args:
        code_block: CodeBlock dataclass instance
        section_id: Section ID for error messages
        
    Returns:
        Section Pydantic model instance
        
    Raises:
        ValueError: If versions list is empty or Section parsing fails
    """
    if not code_block.versions:
        raise ValueError(f"No versions found in code_block for section: {section_id}")
    
    # Get the most recent version (last element)
    latest_version = code_block.versions[-1]
    
    # Validate and parse into Section model
    try:
        section = Section.model_validate(latest_version)
        return section
    except Exception as e:
        raise ValueError(
            f"Failed to parse Section from code_block.versions[-1] for section {section_id}: {str(e)}"
        )


def _extract_sections_and_base_template_jsons(
    unique_sections: Dict[str, ProdSectionDocuments],
    section_id_list: List[str],
    section_keyed_populated_template_jsons: Optional[Dict[str, Any]],
    section_id_and_index_mapping: Optional[List],
) -> Tuple[Dict[str, Section], Dict[str, Dict[str, Any]], Dict[str, Dict[str, Any]]]:
    """
    Extract Section objects and base template JSONs per occurrence.

    Returns:
        (section_objects, base_template_jsons, section_code_generation_config)
    """
    section_objects: Dict[str, Section] = {}
    base_template_jsons: Dict[str, Dict[str, Any]] = {}
    section_code_generation_config: Dict[str, Dict[str, Any]] = {}

    use_override = (
        section_keyed_populated_template_jsons is not None
        and section_id_and_index_mapping is not None
    )

    for index, section_id in enumerate(section_id_list):
        prod_section = unique_sections[section_id]
        section = _extract_section_from_code_block(prod_section.code_block, section_id)
        section_objects[section_id] = section

        if use_override:
            mapping_entry = section_id_and_index_mapping[index]
            lookup_key = mapping_entry[0]
            assert mapping_entry[1] == index
            assert mapping_entry[0].startswith(section_id), (
                f"populated_template_json override: lookup_key must start with section_id. "
                f"Caller must pass section_id (prod metadata _id), not original_section_id. "
                f"lookup_key={lookup_key!r} section_id={section_id!r}"
            )
            populated_template_json = section_keyed_populated_template_jsons[lookup_key]
        else:
            if prod_section.section_metadata.ipsum_lorem_metadata is None:
                raise ValueError(
                    f"ipsum_lorem_metadata is None for section: {section_id}. "
                    "Cannot extract populated_template_json."
                )
            populated_template_json = prod_section.section_metadata.ipsum_lorem_metadata.populated_template_json

        occurrence_lookup_key = f"{section_id}_{index}"
        base_template_jsons[occurrence_lookup_key] = populated_template_json.copy()
        section_code_generation_config[section_id] = prod_section.section_metadata.section_code_generation_config

    return section_objects, base_template_jsons, section_code_generation_config


async def _upload_css_js_assets(
    section_objects: Dict[str, Section],
    s3_dir: str,
    db: AsyncIOMotorDatabase,
) -> str:
    """Upload CSS/JS assets; returns asset path or empty string on failure."""
    try:
        status_or_css_js_assets_path = await batch_get_assets_path_for_sections(
            sections=section_objects,
            s3_dir=s3_dir,
            db=db,
        )
        if status_or_css_js_assets_path.status:
            logger.info(f"✓ Asset upload optimization: {status_or_css_js_assets_path.message}")
            return status_or_css_js_assets_path.response
        msg = status_or_css_js_assets_path.message or "Unknown error"
        logger.error(f"⚠ Warning: Asset upload failed: {msg}")
        if "credentials" in msg.lower() or "aws" in msg.lower():
            logger.error(
                "  Hint: Set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY "
                "in your environment for S3 uploads."
            )
        elif "upload" in msg.lower() or "s3" in msg.lower():
            logger.error("  Hint: Check S3 bucket permissions, network connectivity, and bucket name.")
        logger.info("  Continuing without asset upload...")
    except Exception as e:
        logger.error(f"⚠ Warning: Asset upload error: {str(e)}")
        logger.info("  Continuing without asset upload...")
        raise ValueError(f"Asset upload failed: {str(e)}") from e
    return ""


def _build_per_section_data(
    section_id_list: List[str],
    section_objects: Dict[str, Section],
    base_template_jsons: Dict[str, Dict[str, Any]],
    section_code_generation_config: Dict[str, Dict[str, Any]],
    css_js_assets_path: str,
    template_unique_section_id_map: Dict[str, str],
    element_to_property_names_to_visible: Optional[Dict[str, Dict[str, bool]]],
    custom_css: Optional[str],
) -> Tuple[
    Dict[str, Dict[str, Any]],
    Dict[str, Dict[str, Any]],
    List[str],
    Dict[str, Dict[str, Any]],
    Dict[str, Dict[str, Any]],
]:
    """
    Process each section and build per-section mappings.

    Returns:
        (section_id_to_section_mapping, section_compiler_dependencies_raw,
         enabled_section_ids, section_editor_field_visibility,
         section_code_generation_config_metadata)
    """
    section_id_to_section_mapping: Dict[str, Dict[str, Any]] = {}
    section_compiler_dependencies_raw: Dict[str, Dict[str, Any]] = {}
    enabled_section_ids: List[str] = []
    section_editor_field_visibility: Dict[str, Dict[str, Any]] = {}
    section_code_generation_config_metadata: Dict[str, Dict[str, Any]] = {}

    for index, section_id in enumerate(section_id_list):
        lookup_key = f"{section_id}_{index}"
        if lookup_key not in template_unique_section_id_map:
            raise ValueError(
                f"lookup_key: {lookup_key} not found in template_unique_section_id_map. Received: {template_unique_section_id_map}"
                "Cannot build template versions."
            )
        schema_section_id = template_unique_section_id_map[lookup_key]
        enabled_section_ids.append(schema_section_id)

        section = section_objects[section_id]
        base_template_json = base_template_jsons[lookup_key]

        template_json = base_template_json.copy()
        template_json["id"] = schema_section_id
        template_json["type"] = schema_section_id
        template_json["index"] = index

        section_id_to_section_mapping[schema_section_id] = section.model_dump()
        section_editor_field_visibility[schema_section_id] = (
            editor_field_visibility_utils.create_section_properties_visibility_map(
                raw_config=section_code_generation_config[section_id],
                element_to_property_names_to_visible=element_to_property_names_to_visible,
            )
        )
        section_code_generation_config_metadata[schema_section_id] = section_code_generation_config[section_id]

        if index == 0 and custom_css is not None:
            section_id_to_section_mapping[schema_section_id]["content"]["section_custom_css"].append(custom_css)

        snippets = {name: asset.value for name, asset in section.content.snippets.items()}
        if "main_local-font.liquid" not in snippets:
            snippets["main_local-font.liquid"] = _get_default_font_snippet()

        section_compiler_dependencies_raw[schema_section_id] = {
            "template_json_for_compiler": template_json,
            "css_js_assets_path": css_js_assets_path,
            "snippets_for_compiler": snippets,
            "file_asset_base_url": "https://your-store.myshopify.com/cdn/shop/files/",
            "parsed_file_asset_url_mapping": {},
        }

    return (
        section_id_to_section_mapping,
        section_compiler_dependencies_raw,
        enabled_section_ids,
        section_editor_field_visibility,
        section_code_generation_config_metadata,
    )


def _assemble_template_build_output(
    section_id_to_section_mapping: Dict[str, Dict[str, Any]],
    section_compiler_dependencies_raw: Dict[str, Dict[str, Any]],
    enabled_section_ids: List[str],
    section_editor_field_visibility: Dict[str, Dict[str, Any]],
    section_code_generation_config_metadata: Dict[str, Dict[str, Any]],
    section_id_list: List[str],
) -> TemplateBuildOutput:
    """Assemble TemplateBuildOutput from per-section data."""
    sections = {
        schema_section_id: SectionBuildData(
            compiler_deps=SectionCompilerDeps(**section_compiler_dependencies_raw[schema_section_id]),
            section_mapping=section_id_to_section_mapping[schema_section_id],
            editor_field_visibility=section_editor_field_visibility[schema_section_id],
            code_generation_config=section_code_generation_config_metadata[schema_section_id],
        )
        for schema_section_id in enabled_section_ids
    }
    return TemplateBuildOutput(
        sections=sections,
        enabled_section_ids=enabled_section_ids,
        section_id_list=section_id_list,
    )


async def build_template_versions(
    section_id_list: List[str],
    db: AsyncIOMotorDatabase,
    s3_dir: str = "boilerplate_files",
    custom_css: Optional[str] = None,
    element_to_property_names_to_visible: Dict[str, Dict[str, bool]] = None,
    populated_template_json_override: Optional[Tuple[Dict[str, Any], List]] = None,
    template_unique_section_id_map: Optional[Dict[str, str]] = None,
) -> TemplateBuildOutput:
    """
    Build template versions object from a list of section IDs.

    Expects db to be SECTION_REPO_PROD_DB (e.g. client[SECTION_REPO_PROD_DB]).

    This function:
    1. Fetches unique sections from MongoDB
    2. Extracts Section objects from code_block.versions[-1]
    3. Extracts and updates template JSON from ipsum_lorem_metadata or populated_template_json_override
    4. Uploads CSS/JS assets with optimization
    5. Returns TemplateBuildOutput

    Args:
        section_id_list: List of section IDs (can contain duplicates, e.g., ['id1', 'id2', 'id1'])
        db: MongoDB database instance (SECTION_REPO_PROD_DB)
        s3_dir: S3 directory for asset uploads (default: "boilerplate_files")
        custom_css: Custom CSS to add to first section (optional)
        element_to_property_names_to_visible: Dictionary mapping element types to property names to visibility
        populated_template_json_override: Optional (section_keyed_populated_template_jsons, section_id_and_index_mapping)
            to use instead of ipsum_lorem_metadata. Callers fetch this from external sources (e.g. autopopulation_snapshots).
        template_unique_section_id_map: Mapping from section_id_index to unique schema section ID

    Returns:
        TemplateBuildOutput instance.

    Raises:
        ValueError: If sections are not found or required data is missing
    """
    if template_unique_section_id_map is None or not template_unique_section_id_map:
        raise ValueError(
            "template_unique_section_id_map is not provided. Cannot build template versions."
        )

    # Step 1: Fetch unique sections
    unique_section_ids = list(set(section_id_list))
    unique_sections = await _fetch_unique_sections(
        section_id_list=unique_section_ids,
        db=db,
    )

    # Step 2: Resolve populated template JSON source
    section_keyed_populated_template_jsons = None
    section_id_and_index_mapping = None
    if populated_template_json_override is not None:
        section_keyed_populated_template_jsons, section_id_and_index_mapping = populated_template_json_override

    # Step 3: Extract Section objects and base template JSONs
    section_objects, base_template_jsons, section_code_generation_config = (
        _extract_sections_and_base_template_jsons(
            unique_sections=unique_sections,
            section_id_list=section_id_list,
            section_keyed_populated_template_jsons=section_keyed_populated_template_jsons,
            section_id_and_index_mapping=section_id_and_index_mapping,
        )
    )

    # Step 4: Upload CSS/JS assets
    css_js_assets_path = await _upload_css_js_assets(
        section_objects=section_objects,
        s3_dir=s3_dir,
        db=db,
    )

    # Step 5: Build per-section data
    (
        section_id_to_section_mapping,
        section_compiler_dependencies_raw,
        enabled_section_ids,
        section_editor_field_visibility,
        section_code_generation_config_metadata,
    ) = _build_per_section_data(
        section_id_list=section_id_list,
        section_objects=section_objects,
        base_template_jsons=base_template_jsons,
        section_code_generation_config=section_code_generation_config,
        css_js_assets_path=css_js_assets_path,
        template_unique_section_id_map=template_unique_section_id_map,
        element_to_property_names_to_visible=element_to_property_names_to_visible,
        custom_css=custom_css,
    )

    # Step 6: Assemble TemplateBuildOutput
    return _assemble_template_build_output(
        section_id_to_section_mapping=section_id_to_section_mapping,
        section_compiler_dependencies_raw=section_compiler_dependencies_raw,
        enabled_section_ids=enabled_section_ids,
        section_editor_field_visibility=section_editor_field_visibility,
        section_code_generation_config_metadata=section_code_generation_config_metadata,
        section_id_list=section_id_list,
    )


async def build_template_versions_response(
    section_id_list: List[str],
    db_instance: AsyncIOMotorDatabase,
    populated_template_json_override: Optional[Tuple[Dict[str, Any], List]] = None,
    template_unique_section_id_map: Optional[Dict[str, str]] = None,
) -> TemplateBuildOutput:
    """
    Build template versions response.

    Expects db_instance to be SECTION_REPO_PROD_DB (e.g. client[SECTION_REPO_PROD_DB]).

    Args:
        section_id_list: List of section IDs
        db_instance: MongoDB database instance (SECTION_REPO_PROD_DB)
        populated_template_json_override: Optional (section_keyed_populated_template_jsons, section_id_and_index_mapping)
            to use instead of ipsum_lorem_metadata
        template_unique_section_id_map: Mapping from section_id_index to unique schema section ID

    Returns:
        TemplateBuildOutput instance.
    """
    element_to_property_names_to_visible = await editor_field_visibility_utils.fetch_editor_visibility_collection(
        db=db_instance,
        collection_name=SECTION_REPO_ELEMENT_FIELD_VISIBILITY_COLLECTION,
    )
    output = await build_template_versions(
        section_id_list=section_id_list,
        db=db_instance,
        s3_dir="boilerplate_files",
        custom_css=None,
        element_to_property_names_to_visible=element_to_property_names_to_visible,
        populated_template_json_override=populated_template_json_override,
        template_unique_section_id_map=template_unique_section_id_map,
    )

    return output