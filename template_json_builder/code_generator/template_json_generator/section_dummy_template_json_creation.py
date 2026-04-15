import json
from typing import Optional, Dict, Any
from template_json_builder.models.schema_and_code import element_level_properties
from template_json_builder.code_generator.template_json_generator.dummy_value_generator import generate_random_property_field_value

_ICON_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" x="0px" y="0px" width="100" height="100" viewBox="0 0 50 50">
<path d="M 25 2 C 12.309295 2 2 12.309295 2 25 C 2 37.690705 12.309295 48 25 48 C 37.690705 48 48 37.690705 48 25 C 48 12.309295 37.690705 2 25 2 z M 25 4 C 36.609824 4 46 13.390176 46 25 C 46 36.609824 36.609824 46 25 46 C 13.390176 46 4 36.609824 4 25 C 4 13.390176 13.390176 4 25 4 z M 25 11 A 3 3 0 0 0 22 14 A 3 3 0 0 0 25 17 A 3 3 0 0 0 28 14 A 3 3 0 0 0 25 11 z M 21 21 L 21 23 L 22 23 L 23 23 L 23 36 L 22 36 L 21 36 L 21 38 L 22 38 L 23 38 L 27 38 L 28 38 L 29 38 L 29 36 L 28 36 L 27 36 L 27 21 L 26 21 L 22 21 L 21 21 z"></path>
</svg>
"""
_STAR_SVG = "<svg width=\"24\" height=\"24\" viewbox=\"0 0 24 24\" fill=\"none\" xmlns=\"http://www.w3.org/2000/svg\" class=\"\">\n        <path stroke=\"inherit\" stroke-width=\"2\" fill=\"inherit\" d=\"M11.6857 1.55835C11.8025 1.18368 12.3328 1.18368 12.4495 1.55835L14.7421 8.91577C14.7941 9.08292 14.9489 9.19678 15.124 9.19678H22.5772C22.9607 9.19678 23.1244 9.68407 22.8188 9.91561L16.7605 14.5054C16.6262 14.6072 16.57 14.7823 16.6202 14.9432L18.9274 22.3476C19.0431 22.7191 18.6141 23.0204 18.3039 22.7855L12.3092 18.2438C12.1663 18.1356 11.9689 18.1356 11.8261 18.2438L5.83131 22.7855C5.52117 23.0204 5.09211 22.7191 5.20787 22.3476L7.51506 14.9432C7.5652 14.7823 7.50907 14.6072 7.37472 14.5054L1.31645 9.91561C1.01084 9.68407 1.17458 9.19678 1.55801 9.19678H9.0113C9.18639 9.19678 9.34111 9.08292 9.3932 8.91577L11.6857 1.55835Z\"></path>\n      </svg>"

def _get_block_size_for_type(overview: Optional[Any], block_type: str) -> int:
    """
    Get the number of instances for a block type from section overview.
    
    Args:
        overview: Section overview data with block_size information
        block_type: The block type to get size for
    
    Returns:
        Number of block instances (defaults to 1 if not found)
    """
    if not overview:
        return 1
    
    if not hasattr(overview, 'block_size') or not overview.block_size:
        return 1
    
    return overview.block_size.get(block_type, 1)


def _get_processed_default_value(field_id: str, section_setting: dict):
    if "custom_svg" in field_id and "custom_svg_url" not in field_id:
        return _STAR_SVG
    elif "svg_text" in field_id:
        return _ICON_SVG
    elif "href" in field_id:
        return "#"
    else:
        default_value =  section_setting.get("default", "")
        return default_value


def generate_template_json_from_mapping(
    section_to_schema: dict[str, element_level_properties.SchemaGenerationResult],
    sections_overview: Optional[Dict[str, Any]] = None,
    section_prefix: str = "",
    use_dummy_values: bool = True
) -> str:
    """
    Generates a template JSON file based on a mapping of section file names to schema results.
    Uses either schema defaults or dummy value generator to generate the template JSON values.
    Supports repeating blocks based on block_size from sections_overview.
    
    Args:
        section_to_schema (dict): A mapping where the key is the section liquid file name, and the value is the schema generation result.
        sections_overview (dict, optional): Mapping of section names to overview data (contains block_size info)
        section_prefix (str, optional): Prefix to apply to section liquid file names. Default is "" (no prefix).
        use_dummy_values (bool, optional): If True, uses dummy value generator; if False, uses schema defaults. Default is True.
    Returns:
        str: A formatted JSON string representing the template file.
    Raises:
        ValueError: If duplicate keys are detected or a schema_result is invalid.
    """
    if not isinstance(section_to_schema, dict):
        raise ValueError("Input must be a dictionary mapping section names to schema results.")

    template_json = {"sections": {}, "order": []}

    for section_liquid_file_name_without_prefix, schema_result in section_to_schema.items():
        section_liquid_file_name = (
            f"{section_prefix}_{section_liquid_file_name_without_prefix}"
            if section_prefix
            else section_liquid_file_name_without_prefix
        )
        
        # Validate input
        if section_liquid_file_name in template_json["sections"]:
            raise ValueError(f"Duplicate section name detected: {section_liquid_file_name}")
        if not schema_result or not isinstance(schema_result, element_level_properties.SchemaGenerationResult):
            raise ValueError(f"Invalid schema result for section: {section_liquid_file_name}")

        # Extract section and block settings
        section_settings = schema_result.section_settings
        block_type_to_block_section_settings = schema_result.block_type_to_block_section_settings

        # Create section data (skip "header" and "paragraph" fields)
        section_data = {}
        for section_setting in section_settings:
            if section_setting.get("type") not in ["header", "paragraph"]:
                field_id = section_setting["id"]
                if use_dummy_values:
                    section_data[field_id] = _generate_dummy_value_from_setting(section_setting)
                else:
                    section_data[field_id] = _get_processed_default_value(field_id, section_setting)

        # Get section overview for block size information
        overview = None
        if sections_overview:
            overview = sections_overview.get(section_liquid_file_name_without_prefix)
            if type(overview) == list:
                assert len(overview) == 1
                overview = overview[0]
        # Create block data (skip "header" and "paragraph" fields)
        blocks = {}
        block_order = []
        
        for block_type, block_settings in block_type_to_block_section_settings.items():
            # Determine how many instances of this block type to create
            block_size = _get_block_size_for_type(overview, block_type)
            
            # Generate multiple block instances if block_size > 1
            for block_index in range(block_size):
                # Generate unique block ID
                block_id = f"{block_type}_{block_index}" if block_size > 1 else block_type
                
                # Generate values for this block instance
                block_data = {}
                for block_setting in block_settings:
                    if block_setting.get("type") not in ["header", "paragraph"]:
                        field_id = block_setting["id"]
                        if use_dummy_values:
                            block_data[field_id] = _generate_dummy_value_from_setting(block_setting)
                        else:
                            block_data[field_id] = _get_processed_default_value(field_id, block_setting)
                
                if block_data:  # Only add non-empty blocks
                    blocks[block_id] = {
                        "type": block_type,
                        "settings": block_data
                    }
                    block_order.append(block_id)

        # Add the section to the template JSON
        section_entry = {
            "type": section_liquid_file_name,
            "settings": section_data
        }

        # Add blocks and block_order only if blocks exist
        if blocks:
            section_entry["blocks"] = blocks
            section_entry["block_order"] = block_order

        # Insert into the template
        template_json["sections"][section_liquid_file_name] = section_entry
        template_json["order"].append(section_liquid_file_name)

    # Return the final JSON as a formatted string
    return json.dumps(template_json, indent=4)


def _generate_dummy_value_from_setting(setting: dict) -> str:
    """
    Helper function to generate dummy values from schema settings.
    This function converts a schema setting dict into the format expected by generate_random_property_field_value.
    Args:
        setting (dict): Schema setting dictionary with keys like 'type', 'options', 'min', 'max', etc.
    Returns:
        Generated dummy value for the setting.
    """
    field_type = setting.get("type")
    # Convert default value to string if it exists, otherwise None
    default_value = setting.get("default")
    default_str = None
    if default_value is not None:
        if isinstance(default_value, bool):
            default_str = str(default_value).lower()
        else:
            default_str = str(default_value)
    # Create a mock ElementPropertyInfo
    mock_shopify_schema_info = element_level_properties.ElementPropertyShopifySchemaInfo(
        shopify_schema_field_type=element_level_properties.ShopifySchemaFieldType(field_type),
        shopify_schema_field_metadata=_extract_metadata_from_setting(setting),
        default=default_str
    )
    # Create minimal autopopulation info if needed
    mock_autopopulation_info = None
    if "helper" in setting:  # If you have helper info in your settings
        mock_autopopulation_info = element_level_properties.ElementPropertyAutopopulationInfo(
            property_value_helper=setting["helper"]
        )
    mock_property_info = element_level_properties.ElementPropertyInfo(
        property_field_name=setting.get("id", ""),
        group_name="mock_group",
        group_position=0,
        shopify_schema_info=mock_shopify_schema_info,
        autopopulation_info=mock_autopopulation_info
    )
    return generate_random_property_field_value("", mock_property_info)


def _extract_metadata_from_setting(setting: dict):
    """
    Extract metadata from schema setting based on field type.
    Args:
        setting (dict): Schema setting dictionary
    Returns:
        Appropriate metadata for the field type
    """
    field_type = setting.get("type")
    
    if field_type == "range":
        return {
            "min": setting.get("min", 0),
            "max": setting.get("max", 100),
            "step": setting.get("step", 1)
        }
    elif field_type == "select":
        options = setting.get("options", [])
        if options and isinstance(options[0], dict) and 'value' in options[0]:
            return [option['value'] for option in options]
        else:
            return options
    else:
        return None