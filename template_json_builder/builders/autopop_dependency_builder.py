from typing import Union, Dict, Any, Optional
from pymongo import MongoClient
from motor.motor_asyncio import AsyncIOMotorClient

from template_json_builder.models.template_build_output import TemplateBuildOutput
from template_json_builder.utils.section_mapping_utils import build_schema_section_ids_and_section_ids
from template_json_builder.autopopulation.autopopulators.graph_state import AutopopDataDependencies
from template_json_builder.models.autopop_dataclasses.prompt_spec.brand_palette import BrandStylePack

from template_json_builder.utils.section_metadata_lookup import section_metadata_retrieval_utils
from template_json_builder.utils.section_metadata_lookup import brand_palette_lookup_utils
from template_json_builder.parsers.prod_section_parser import get_prod_section_documents
from template_json_builder.db.queries import diagnose_section_not_found, SECTION_REPO_PROD_DB
from template_json_builder.utils.section_metadata_lookup import structure_json_mapping_utils

from template_json_builder.autopopulation.section_parser import parse_section_to_template_generation
from template_json_builder.autopopulation.autopopulators.graph_state import AutopopCodeDependencies
from template_json_builder.models.schema_and_code.section_schema_properties import SectionData

from template_json_builder.ipsum_lorem_agents.default_content_provider.default_palette_builder.default_neutral_palette import create_custom_brand_style_pack_with_preview

def validate_palette_and_fonts_input(palette_and_fonts_input: Dict[str, Any]) -> bool:
    """
    Validate palette and fonts input structure.
    
    Expected format:
    {
        'palette_input': {
            'primary': '#FF6B35',
            'secondary': '#1A0F0A',
            'accent': '#FFB627',
            'background': '#FFFFFF',
            'palette_id': 'friendly-3',  # optional
            'category': 'friendly'        # optional
        },
        'font_family': '"Londrina Solid", sans-serif'
    }
    
    Args:
        palette_and_fonts_input: Dictionary containing palette_input and font_family
    
    Returns:
        True if valid, False otherwise
    """
    if not isinstance(palette_and_fonts_input, dict):
        return False
    
    # Check for required top-level keys
    if 'palette_input' not in palette_and_fonts_input:
        return False
    
    if 'font_family' not in palette_and_fonts_input:
        return False
    
    palette_input = palette_and_fonts_input['palette_input']
    font_family = palette_and_fonts_input['font_family']
    
    # Validate palette_input is a dict
    if not isinstance(palette_input, dict):
        return False
    
    # Validate font_family is a string
    if not isinstance(font_family, str) or not font_family.strip():
        return False
    
    # Validate required palette keys: primary, secondary, accent, background
    required_palette_keys = ['primary', 'secondary', 'accent', 'background']
    for key in required_palette_keys:
        if key not in palette_input:
            return False
        # Validate color values are strings (hex colors)
        color_value = palette_input[key]
        if not isinstance(color_value, str) or not color_value.strip():
            return False
    
    return True

async def build_data_dependencies(
    template_output: TemplateBuildOutput,
    brand_url: str,
    mongo_client: Union[MongoClient, AsyncIOMotorClient],
    palette_and_fonts_input: Optional[Dict[str, Any]] = None,
) -> AutopopDataDependencies:
    """
    Build data dependencies for autopopulation.

    Expects mongo_client to have SECTION_REPO_PROD_DB database.
    """
    schema_section_ids_and_section_ids = build_schema_section_ids_and_section_ids(
        template_output.enabled_section_ids,
        template_output.section_id_list,
    )
    aggregate_section_image_metadata = {
        'desktop': {},
        'mobile': {}
    }
    aggregate_section_parent_metadata = []
    aggregate_section_description_metadata = {
        "schema": "section_metadata_v1",
        "generated_at": "",
        "sections": {}
    }

    db = mongo_client[SECTION_REPO_PROD_DB]

    for index, (section_schema_id, section_id) in enumerate(schema_section_ids_and_section_ids):
        prod_section = await get_prod_section_documents(section_id=section_id, db=db)
        if prod_section is None:
            reason = await diagnose_section_not_found(section_id, db)
            raise ValueError(f"Section metadata not found for section_id: {section_id}. {reason}")
        section_metadata = prod_section.section_metadata
        # Fetch and aggregate section image metadata
        section_image_metadata = section_metadata_retrieval_utils.get_section_image_metadata_from_section_metadata(
            section_metadata=section_metadata,
            schema_section_id=section_schema_id
        )
        aggregate_section_image_metadata['desktop'].update(section_image_metadata['desktop'])
        aggregate_section_image_metadata['mobile'].update(section_image_metadata['mobile'])

        # Fetch and aggregate section parent metadata
        section_parent_metadata = section_metadata_retrieval_utils.get_section_parent_metadata_from_section_metadata(
            section_metadata=section_metadata,
            schema_section_id=section_schema_id
        )
        aggregate_section_parent_metadata.extend(section_parent_metadata)

        # Fetch and aggregate section description metadata
        section_description_metadata = section_metadata_retrieval_utils.get_section_description_metadata_from_section_metadata(
            section_metadata=section_metadata,
            schema_section_id=section_schema_id,
            section_l0=prod_section.developer_section.section_l0,
            section_l1=prod_section.developer_section.section_l1,
        )
        aggregate_section_description_metadata['sections'].update(section_description_metadata['sections'])


    if validate_palette_and_fonts_input(palette_and_fonts_input):
        brand_stylepack, _ = create_custom_brand_style_pack_with_preview(
            palette_input=palette_and_fonts_input['palette_input'],
            font_family=palette_and_fonts_input['font_family'],
            include_mobile=True
        )
    else:
        assert brand_url is not None and brand_url != ""
        # Get the brand style pack from styles db
        brand_style_pack_db_response = await brand_palette_lookup_utils.get_brand_by_url(
            brand_url=brand_url, 
            db=mongo_client['styles']
        )
        assert brand_style_pack_db_response is not None
        brand_stylepack = BrandStylePack(**brand_style_pack_db_response['style_pack'])

    
    brand_stylepack.brand_url = brand_url

    # Get the structure json mapping from styles db
    structue_json = await structure_json_mapping_utils.get_structure_json_mapping(
        db=mongo_client['styles']
    )

    data_deps = AutopopDataDependencies(
        brand_stylepack_data=brand_stylepack,
        section_metadata_data=aggregate_section_description_metadata,
        image_dimensions_metadata_data=aggregate_section_image_metadata,
        elements_parents_metadata_data=aggregate_section_parent_metadata,
        semantic_name_description_data=structue_json
    )
    return data_deps


async def build_code_dependencies(
    template_output: TemplateBuildOutput,
) -> AutopopCodeDependencies:
    """
    Build code dependencies for autopopulation.
    """
    schema_section_ids_and_section_ids = build_schema_section_ids_and_section_ids(
        template_output.enabled_section_ids,
        template_output.section_id_list,
    )

    parsed_sections = []
    original_json = {}

    for index, (section_schema_id, section_id) in enumerate(schema_section_ids_and_section_ids):
        section_data = template_output.sections[section_schema_id]
        raw_config = section_data.code_generation_config
        parsed_config = SectionData.model_validate(raw_config)
        expanded_template_json = section_data.compiler_deps.template_json_for_compiler
        liquid_schema = section_data.section_mapping['content']['liquid_schema']

        parsed_section = parse_section_to_template_generation(
            section_code_generation_config=parsed_config,
            shopify_schema=liquid_schema,
            section_template_json=expanded_template_json,
            use_expanded_format=True
        )
        parsed_sections.append(parsed_section)
        original_json[parsed_section.id] = expanded_template_json

    code_deps = AutopopCodeDependencies(
        parsed_sections=parsed_sections,
        original_json=original_json
    )
    return code_deps