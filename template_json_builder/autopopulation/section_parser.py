"""
Main section parser that orchestrates the parsing pipeline for converting
Shopify section data into SectionTemplateJsonGeneration dataclass.
"""

from typing import Dict, Any
from template_json_builder.models.autopop_dataclasses.section_autopopulation import SectionAndBlockSettings
from template_json_builder.models.autopop_dataclasses.section_autopopulation import (
    SectionTemplateJsonGeneration,
    ElementTemplateJsonGeneration,
    SchemaExtrasDefinition,
    ElementTemplateAutopopulationMetaData
)
from template_json_builder.models.schema_and_code.section_schema_properties import SectionData
from template_json_builder.autopopulation.utils.field_classifier import classify_schema_fields, classify_schema_fields_expanded
from template_json_builder.autopopulation.utils.settings_extractor import extract_element_settings, extract_element_settings_expanded
from template_json_builder.autopopulation.utils.block_processor import extract_block_info, extract_block_info_expanded


def parse_section_to_template_generation(
    section_code_generation_config: SectionData,
    shopify_schema: dict,
    section_template_json: dict,
    use_expanded_format: bool
) -> SectionTemplateJsonGeneration:
    """
    Parse a section from boilerplate data and Shopify schema into SectionTemplateJsonGeneration.
    
    Args:
        section_code_generation_config: Section code generation config
        shopify_schema: Shopify schema for the section
        section_template_json: Template JSON with presets
        use_expanded_format: Whether to use expanded format
    Returns:
        SectionTemplateJsonGeneration dataclass
    """
    shopify_section_type = section_template_json.get('type', None)
    shopify_section_name = section_template_json.get('name', None)
    shopify_section_id = None
    shopify_section_index = None
    if shopify_section_name is None:
        shopify_section_name = shopify_section_type
    if use_expanded_format:
        shopify_section_id = section_template_json.get('id', None)
        shopify_section_index = section_template_json.get('index', None)

    # Classify schema fields
    if use_expanded_format:
        element_id_keyed_settings, extra_fields = classify_schema_fields_expanded(
                shopify_schema, 
                section_code_generation_config
        )
    else:
        element_id_keyed_settings, extra_fields = classify_schema_fields(
            shopify_schema, 
            section_code_generation_config
        )
    
    # Map elements to template generation
    elements = []
    for element in section_code_generation_config.elements:
        element_id = element.element_data.element_id
        block_type = element.element_data.block_type
        
        # Get existing settings for this element
        if use_expanded_format:
            existing_settings = extract_element_settings_expanded(
                element_id, 
                element_id_keyed_settings[(element_id, block_type)], 
                section_template_json
            )
        else:
            existing_settings = extract_element_settings(
                element_id, 
                element_id_keyed_settings[(element_id, block_type)], 
                section_template_json
            )
        # Build ElementTemplateJsonGeneration
        element_template = ElementTemplateJsonGeneration(
            codegen=element,  # SectionElementDef
            existing_settings=existing_settings,
            autopopulation_metadata=ElementTemplateAutopopulationMetaData(),  # Empty for now
            generated_settings=SectionAndBlockSettings()  # Empty for now, will be filled by autopopulation
        )
        elements.append(element_template)
    
    # Extract block info
    if use_expanded_format:
        block_counts, block_order = extract_block_info_expanded(section_template_json)
    else:
        block_counts, block_order = extract_block_info(section_template_json)
    
    # Extract extra section settings
    if use_expanded_format:
        section_extras_template_json = extract_element_settings_expanded(
            "extra_section_settings",
            extra_fields, 
            section_template_json
        )
    else:
        section_extras_template_json = extract_element_settings(
            "extra_section_settings",
            extra_fields, 
            section_template_json
        )

    # Build final structure
    result = SectionTemplateJsonGeneration(
        section_name=shopify_section_name,
        section_type=shopify_section_type,
        id=shopify_section_id,
        index=shopify_section_index,
        elements=elements,
        block_type_to_count_mapping=dict(block_counts),
        block_order=block_order,
        section_extras_schema=SchemaExtrasDefinition(
            section_fields=extra_fields["section"],
            block_type_to_settings=extra_fields["blocks"]
        ),
        section_extras_template_json=section_extras_template_json
    )
    
    return result
