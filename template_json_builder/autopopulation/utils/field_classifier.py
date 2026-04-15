"""
Field classification utilities for mapping Shopify schema fields to existing elements.
"""

from typing import Dict, Tuple, Any 
from template_json_builder.models.schema_and_code.section_schema_properties import SectionData
from collections import defaultdict
from template_json_builder.autopopulation.autopopulators.element_level_populators.utils import element_property_schema_generation_utils
import logging
logger = logging.getLogger(__name__)
def process_section_detail_for_open_field_mapping(sections_detail):
    grouped_mapping = defaultdict(list)

    for element in sections_detail.elements:
        block_type = element.element_data.block_type if element.element_data.block_type != 'wwai_base_settings' else None
        group_key = (element.element_data.element_id, block_type)

        if element.is_control_variable:
            grouped_mapping[group_key] = [{
                    "open_field_name": element.element_data.element_id,
                    "open_field_created_inside_section_setting": block_type is None,
                    "element_id": element.element_data.element_id,
                    "property_name": None,
                    "device": None
                }]
            continue

        element_id = element.element_data.element_id
        should_css_be_defined_inside_block = element.element_data.should_css_be_defined_inside_block
        
        grouped_mapping[group_key] = []
        for prop in element.element_data.element_info.properties:
            add_content_open_field = element.element_data.add_content_open_field
            should_skip = element_property_schema_generation_utils.should_skip_property(
                element.element_data.element_info.element_type,
                prop.property_field_name,
                add_content_open_field
            )
            if should_skip:
                logger.info(f"skipping property: {prop.property_field_name}")
                continue
            
            property_name = prop.property_field_name
            does_differ = prop.styles_info.differ_across_devices
            varies_across_blocks = prop.shopify_schema_info.varies_across_blocks

            device_list = element_property_schema_generation_utils.get_device_list(does_differ)

            for device in device_list:
                open_field_name = element_property_schema_generation_utils.generate_open_field_id_for_element_property_for_device(
                    element_id,
                    prop,
                    device=device
                )

                open_field_created_inside_section_setting = True
                # Decide grouping key
                if block_type is not  None:
                    open_field_created_inside_section_setting = False
                    if not should_css_be_defined_inside_block and not varies_across_blocks:
                        open_field_created_inside_section_setting = True

                grouped_mapping[group_key].append({
                    "open_field_name": open_field_name,
                    "open_field_created_inside_section_setting": open_field_created_inside_section_setting,
                    "element_id": element_id,
                    "property_name": property_name,
                    "device": device
                })

    return grouped_mapping


def _print_expected_structure(expected_section_settings, expected_block_settings):
    """Print the expected structure in a formatted way."""
    logger.info("\n" + "="*100)
    logger.info("EXPECTED STRUCTURE:")
    logger.info("="*100)
    logger.info(f"Expected Section Settings ({len(expected_section_settings)}):")
    for field in sorted(expected_section_settings):
        logger.info(f"  {field}")
    
    logger.info(f"\nExpected Block Settings:")
    for block_type, fields in expected_block_settings.items():
        logger.info(f"  Block Type '{block_type}' ({len(fields)} fields):")
        for field in sorted(fields):
            logger.info(f"    {field}")
    
    logger.info("="*100)


def _build_expected_structure(open_field_mapping):
    """Build expected section and block settings from open field mapping."""
    expected_section_settings = {}
    expected_block_settings = {}
    
    for (element_id, block_type), fields in open_field_mapping.items():
        for field_info in fields:
            open_field_name = field_info["open_field_name"]
            is_section_setting = field_info["open_field_created_inside_section_setting"]
            
            if block_type is None:
                assert is_section_setting, f"Field {open_field_name}, block type {block_type} is not a section setting"
            
            if is_section_setting:
                # Field should be in section settings
                expected_section_settings[open_field_name] = (element_id, block_type)
            else:
                # Field should be in block settings
                if block_type not in expected_block_settings:
                    expected_block_settings[block_type] = {}
                expected_block_settings[block_type][open_field_name] = (element_id, block_type)
    
    return expected_section_settings, expected_block_settings


def classify_schema_fields(
    shopify_schema: dict,
    section_code_generation_config: SectionData
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    Classify schema fields into mapped (to existing elements) and extra (not mapped).
    
    Args:
        shopify_schema: Shopify schema for the section
        section_code_generation_config: Section data from boilerplate
        
    Returns:
        Tuple of (mapped_fields, extra_fields)
    """
    # Build element ID lookup
    open_field_mapping = process_section_detail_for_open_field_mapping(
        section_code_generation_config
    )
    
    # Build expected structure from open_field_mapping
    expected_section_settings, expected_block_settings = _build_expected_structure(
        open_field_mapping
    )
    
    # _print_expected_structure(expected_section_settings, expected_block_settings)
    
    element_id_keyed_settings = {}
    extra_fields = {"section": [], "blocks": {}}
    
    # Process section-level settings.
    for field in shopify_schema.get("settings", []):
        # Skip fields without id (like headers)
        if "id" not in field:
            continue
            
        setting_id = field["id"]
        
        # Check if this field should be in section settings
        if setting_id in expected_section_settings:
            element_id = expected_section_settings[setting_id]
            if element_id not in element_id_keyed_settings:
                element_id_keyed_settings[element_id] =  {"section": [], "blocks": {}}
            element_id_keyed_settings[element_id]["section"].append(setting_id)
        else:
            extra_fields["section"].append(setting_id)
    

    # Process block-level settings.
    for block in shopify_schema.get("blocks", []):
        block_type = block.get("type", None)
        assert block_type is not None
        if block_type not in extra_fields["blocks"]:
            extra_fields["blocks"][block_type] = []
        
        for field in block.get("settings", []):
            # Skip fields without id (like headers)
            if "id" not in field:
                continue
                
            setting_id = field["id"]
            
            # Check if this field should be in this block type's settings
            if (block_type in expected_block_settings and 
                setting_id in expected_block_settings[block_type]):
                element_id = expected_block_settings[block_type][setting_id]
                if element_id not in element_id_keyed_settings:
                    element_id_keyed_settings[element_id] =  {"section": [], "blocks": {}}
                if block_type not in element_id_keyed_settings[element_id]["blocks"]:
                    element_id_keyed_settings[element_id]["blocks"][block_type] = []
                element_id_keyed_settings[element_id]["blocks"][block_type].append(setting_id)
            else:
                extra_fields["blocks"][block_type].append(setting_id)
        
    return element_id_keyed_settings, extra_fields


def classify_schema_fields_expanded(
    shopify_schema: dict,
    section_code_generation_config: SectionData
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    Classify schema fields for expanded format into mapped (to existing elements) and extra (not mapped).
    
    Args:
        shopify_schema: Shopify schema for the section
        section_code_generation_config: Section data from boilerplate
        
    Returns:
        Tuple of (mapped_fields, extra_fields)
    """
    # Build element ID lookup
    open_field_mapping = process_section_detail_for_open_field_mapping(
        section_code_generation_config
    )
    
    # Build expected structure from open_field_mapping
    expected_section_settings, expected_block_settings = _build_expected_structure(
        open_field_mapping
    )
    
    element_id_keyed_settings = {}
    extra_fields = {"section": [], "blocks": {}}
    
    # Process section-level settings (same as regular format)
    for field in shopify_schema.get("settings", []):
        # Skip fields without id (like headers)
        if "id" not in field:
            continue
            
        setting_id = field["id"]
        
        # Check if this field should be in section settings
        if setting_id in expected_section_settings:
            element_id = expected_section_settings[setting_id]
            if element_id not in element_id_keyed_settings:
                element_id_keyed_settings[element_id] = {"section": [], "blocks": {}}
            element_id_keyed_settings[element_id]["section"].append(setting_id)
        else:
            extra_fields["section"].append(setting_id)
    
    # Process block-level settings for expanded format
    # In expanded format, blocks are a list, not a dict
    for block in shopify_schema.get("blocks", []):
        block_type = block.get("type", None)
        assert block_type is not None, f"Block missing type: {block}"
        
        if block_type not in extra_fields["blocks"]:
            extra_fields["blocks"][block_type] = []
        
        for field in block.get("settings", []):
            # Skip fields without id (like headers)
            if "id" not in field:
                continue
                
            setting_id = field["id"]
            
            # Check if this field should be in this block type's settings
            if (block_type in expected_block_settings and 
                setting_id in expected_block_settings[block_type]):
                element_id = expected_block_settings[block_type][setting_id]
                if element_id not in element_id_keyed_settings:
                    element_id_keyed_settings[element_id] = {"section": [], "blocks": {}}
                if block_type not in element_id_keyed_settings[element_id]["blocks"]:
                    element_id_keyed_settings[element_id]["blocks"][block_type] = []
                element_id_keyed_settings[element_id]["blocks"][block_type].append(setting_id)
            else:
                extra_fields["blocks"][block_type].append(setting_id)
    
    return element_id_keyed_settings, extra_fields
