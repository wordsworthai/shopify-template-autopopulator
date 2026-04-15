from template_json_builder.models.schema_and_code import element_level_properties
from template_json_builder.code_generator.schema_generator import element_property_schema_generation

def process_header_content_for_readability(content: str) -> str:
    """
    Processes the content for better readability and ensures the length of the output 
    is always less than 50 characters.

    Args:
        content (str): The raw content to process.

    Returns:
        str: The processed, human-readable content with a length less than 50.
    """
    # Replace underscores or hyphens with spaces, strip extra whitespace, and convert to title case
    processed_content = content.replace("_", " ").replace("-", " ").strip().title()
    
    # Check if the length exceeds 50 and add ellipsis if necessary
    if len(processed_content) > 50:
        return processed_content[:47].rstrip() + "..."  # Ensure the output is < 50 chars
    
    return processed_content


def get_sorted_keys_by_value(input_dict):
    """
    Sorts the keys of a dictionary based on their values in ascending order and returns a list of keys.

    Args:
        input_dict (dict): A dictionary with keys as strings and values as integers or sortable elements.

    Returns:
        list: A list of keys sorted by their corresponding values.
    """
    # Sort the dictionary by its values and return the sorted keys
    return [key for key, _ in sorted(input_dict.items(), key=lambda item: item[1])]


def update_group_to_position_mapping(group_to_position_mapping, group_name, group_position):
    """
    Ensures group position consistency in the mapping.
    """
    if group_name not in group_to_position_mapping:
        group_to_position_mapping[group_name] = group_position
    elif group_to_position_mapping[group_name] != group_position:
        raise ValueError(
            f"Inconsistent group position for '{group_name}': "
            f"expected {group_to_position_mapping[group_name]}, got {group_position}"
        )


def add_to_schema_group(
    schema_group_mapping,
    group_name_mapping,
    group_name,
    group_position,
    property_schema_definitions
):
    """
    Adds property schema definitions to the given schema group and updates the position mapping.
    """
    schema_group_mapping.setdefault(group_name, []).extend(property_schema_definitions)
    update_group_to_position_mapping(group_name_mapping, group_name, group_position)


def should_skip_property(element_type, property_name, add_content_open_field):
    """
    Determines if a property should be skipped based on the element type and configuration.
    """
    skip_conditions = {
        element_level_properties.ElementType.TEXT.value: ['text-content'],
        element_level_properties.ElementType.IMAGE.value: ['src'],
        element_level_properties.ElementType.BUTTON.value: ['href']
    }

    return (
        not add_content_open_field and
        property_name in skip_conditions.get(element_type, [])
    )


def process_element_property(
    element_code_generation_config,
    element_property_info,
    section_schema_fields_group_name_keyed,
    block_schema_fields_group_name_keyed,
    section_group_name_to_position_mapping,
    block_group_name_to_position_mapping,
    brand_metadata
):
    """
    Processes a single element property and adds it to the appropriate schema group.
    """
    property_schema_definitions = element_property_schema_generation.generate_element_property_schema_definition(
        element_id=element_code_generation_config.element_id,
        element_property_info=element_property_info,
        brand_metadata=brand_metadata
    )
    group_name = element_property_info.group_name
    group_position = element_property_info.group_position

    # Determine where to add the property
    if element_code_generation_config.is_element_inside_block:
        if element_code_generation_config.should_css_be_defined_inside_block:
            add_to_schema_group(
                block_schema_fields_group_name_keyed,
                block_group_name_to_position_mapping,
                group_name,
                group_position,
                property_schema_definitions
            )
        elif element_property_info.shopify_schema_info.varies_across_blocks:
            add_to_schema_group(
                block_schema_fields_group_name_keyed,
                block_group_name_to_position_mapping,
                group_name,
                group_position,
                property_schema_definitions
            )
        else:
            add_to_schema_group(
                section_schema_fields_group_name_keyed,
                section_group_name_to_position_mapping,
                group_name,
                group_position,
                property_schema_definitions
            )
    else:
        add_to_schema_group(
            section_schema_fields_group_name_keyed,
            section_group_name_to_position_mapping,
            group_name,
            group_position,
            property_schema_definitions
        )


def process_element_properties(
    element_code_generation_config,
    section_schema_fields_group_name_keyed,
    block_schema_fields_group_name_keyed,
    section_group_name_to_position_mapping,
    block_group_name_to_position_mapping,
    brand_metadata
):
    """
    Iterates over all properties of an element and processes each.
    """
    element_type = element_code_generation_config.element_info.element_type
    for element_property_info in element_code_generation_config.element_info.properties:
        if should_skip_property(
            element_type,
            element_property_info.property_field_name,
            element_code_generation_config.add_content_open_field
        ):
            continue

        process_element_property(
            element_code_generation_config,
            element_property_info,
            section_schema_fields_group_name_keyed,
            block_schema_fields_group_name_keyed,
            section_group_name_to_position_mapping,
            block_group_name_to_position_mapping,
            brand_metadata
        )


def generate_schema_for_group(element_id, group_name, schema_fields_group_name_keyed):
    """
    Generates schema entries for a specific group.
    """
    group_schema = [
        {
            "type": "header",
            "content": process_header_content_for_readability(f"{group_name} ({element_id})")
        }
    ]
    group_schema.extend(schema_fields_group_name_keyed[group_name])
    return group_schema


def generate_element_level_schema(element_code_generation_config, brand_metadata = {}):
    """
    Generates section and block-level schemas for a given element.
    """
    # Initialize schema mappings
    section_schema_fields_group_name_keyed = {}
    block_schema_fields_group_name_keyed = {}
    section_group_name_to_position_mapping = {}
    block_group_name_to_position_mapping = {}

    # Process element properties
    process_element_properties(
        element_code_generation_config,
        section_schema_fields_group_name_keyed,
        block_schema_fields_group_name_keyed,
        section_group_name_to_position_mapping,
        block_group_name_to_position_mapping,
        brand_metadata
    )

    # Generate section schema
    section_settings_schema = []
    for section_group_name in get_sorted_keys_by_value(section_group_name_to_position_mapping):
        if not section_settings_schema:
            section_settings_schema.append({"type": "header", "content": process_header_content_for_readability(element_code_generation_config.element_id)})
        section_settings_schema.extend(
            generate_schema_for_group(
                element_code_generation_config.element_id,
                section_group_name,
                section_schema_fields_group_name_keyed,
            )
        )

    # Generate block schema
    block_type_to_block_settings_schema = {}
    for block_group_name in get_sorted_keys_by_value(block_group_name_to_position_mapping):
        block_type = element_code_generation_config.block_type
        if block_type not in block_type_to_block_settings_schema:
            block_type_to_block_settings_schema[block_type] = [{"type": "header", "content": process_header_content_for_readability(element_code_generation_config.element_id)}]
        block_type_to_block_settings_schema[block_type].extend(
            generate_schema_for_group(
                element_code_generation_config.element_id,
                block_group_name,
                block_schema_fields_group_name_keyed,
            )
        )

    return section_settings_schema, block_type_to_block_settings_schema