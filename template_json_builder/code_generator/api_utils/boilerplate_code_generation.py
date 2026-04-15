"""
API for generating boilerplate code from element level properties and schema.
"""
from typing import List, Dict, Any, Tuple
from motor.motor_asyncio import AsyncIOMotorDatabase

from template_json_builder.code_generator.sheet_utils import elp_sheet_utils
from template_json_builder.code_generator.sheet_utils import new_template_section_overview_sheet_utils
from template_json_builder.code_generator.code_generator import section_builder
from template_json_builder.code_generator.schema_generator.shopify_utils.shopify_upload import shopify_output_utils
from template_json_builder.lib.utils import csv_utils
from template_json_builder.models.schema_and_code import section_schema_properties
from template_json_builder.code_generator.api_utils.element_level_properties import read_element_level_properties
from template_json_builder.code_generator.schema_generator.shopify_utils.shopify_asset_writer import (
    SectionJson,
)
from template_json_builder.code_generator.api_utils.wwai_schema import get_schema_for_section


async def create_section_code_generation_config(
    schema_data: Dict[str, Any],
    db: AsyncIOMotorDatabase,
) -> Tuple[section_schema_properties.SectionData, str]:
    """
    Build SectionData and section_liquid_filename from schema_data and element level properties.

    Fetches element level properties from DB, parses schema rows into SectionElementDef,
    and returns SectionData plus the section liquid filename.

    Args:
        schema_data: Dict with "schema" key (list of element rows).
        db: MongoDB database instance (should be SECTION_REPO_PROD_DB).

    Returns:
        Tuple of (SectionData, section_liquid_filename).

    Raises:
        ValueError: If schema is invalid or element level properties not found.
    """
    schema = schema_data.get("schema") or []
    if not schema:
        raise ValueError("schema_data must contain a non-empty 'schema' array.")

    grouped_items = csv_utils.group_dict_list_on_key(
        schema,
        keyfn=lambda x: x["section_liquid_name"],
    )
    if len(grouped_items) != 1:
        raise ValueError(
            f"Expected exactly one section in schema, got {len(grouped_items)}."
        )
    section_liquid_filename = list(grouped_items.keys())[0]

    element_level_properties_worksheet = await read_element_level_properties(db)
    if not element_level_properties_worksheet:
        raise ValueError(
            "Element level properties not found in DB. Run ingest_element_level_properties first."
        )

    element_type_keyed_element_info = elp_sheet_utils.group_and_parse_element_info(
        element_level_properties_worksheet
    )

    sections_element_def_list = [
        new_template_section_overview_sheet_utils.parse_row_to_section_element(
            row,
            element_type_keyed_element_info,
        )
        for row in schema
    ]

    section_data = section_schema_properties.SectionData(
        section_liquid_file_name=section_liquid_filename,
        section_name=section_liquid_filename,
        elements=sections_element_def_list,
    )

    return section_data, section_liquid_filename


async def boilerplate_code_generator(
    section_id: str,
    db: AsyncIOMotorDatabase,
) -> SectionJson:
    """
    Generate boilerplate section JSON from element level properties (from DB) and schema.

    Fetches element level properties from MongoDB internally (no args for that).
    Runs the same logic as boilerplate_dev.ipynb: groups schema by section, parses rows
    into SectionElementDef, builds sections, and returns section JSON for each section.

    Args:
        db: MongoDB database instance (should be SECTION_REPO_PROD_DB).
        schema: List of dicts (section schema definition rows). Each dict has keys like
            section_liquid_name, element_id, element_type, block_type, etc.

    Returns:
        List of SectionJson (one per section in schema), suitable for template.section_list
        or write_template_to_local_fs.
    """
    schema_data = await get_schema_for_section(section_id=section_id, db=db)
    if not schema_data or "schema" not in schema_data:
        raise ValueError(
            f"Schema not found for section_id={section_id}. Ensure section exists and has versions."
        )

    section_data, section_liquid_filename = await create_section_code_generation_config(
        schema_data=schema_data, db=db
    )

    section_output = section_builder.build_section_from_section_details(
        section_liquid_filename,
        section_data,
    )
    complete_section = shopify_output_utils.build_single_section(section_output)
    return complete_section