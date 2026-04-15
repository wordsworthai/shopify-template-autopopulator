from template_json_builder.code_generator.schema_generator import element_property_schema_generation
from template_json_builder.models.schema_and_code import element_level_properties


def generate_device_specific_variable_names(element_code_generation_config, property_field_type_value):
    """
    Generate a mapping of device-specific variable names based on the given element configuration.

    Parameters:
        element_code_generation_config: Configuration object containing element information.
        property_field_type_value: The value of the property field type to filter by (e.g., LAYOUT_CONTROL_PROPERTY.value).

    Returns:
        dict: A dictionary where keys are devices and values are lists of variable names specific to those devices.
    """
    device_specfic_variable_names = {}

    for element_property_info in element_code_generation_config.element_info.properties:
        if element_property_info.styles_info.property_field_type != property_field_type_value:
            continue
        
        does_property_differ_across_devices = element_property_info.styles_info.differ_across_devices
        assert does_property_differ_across_devices is not None

        device_list = element_property_schema_generation.get_device_list(does_property_differ_across_devices)

        prefix = get_liquid_variable_prefix(element_code_generation_config, element_property_info)

        for device in device_list:
            schema_open_field_name = element_property_schema_generation.generate_open_field_id_for_element_property_for_device(
                element_code_generation_config.element_id,
                element_property_info,
                device=device
            )
            if device not in device_specfic_variable_names:
                device_specfic_variable_names[device] = {}
            device_specfic_variable_names[device][element_property_info.property_field_name] = prefix + "." + schema_open_field_name
    return device_specfic_variable_names


def validate_and_extract_device_agnostic_variable_mapping(input_dict):
    """
    Validates that the input dictionary has exactly one key which is an empty string,
    and its associated value is a dictionary. Returns that dictionary.

    Parameters:
        input_dict (dict): The dictionary to validate and extract the value from.

    Returns:
        dict: The dictionary associated with the empty string key.

    Raises:
        AssertionError: If the dictionary does not meet the validation criteria.
    """
    # Ensure the dictionary has exactly one key-value pair
    assert len(input_dict) == 1, (f"Dictionary must have exactly one key-value pair. {input_dict}")

    # Ensure the only key is an empty string
    key = next(iter(input_dict))
    assert key == "", "The key must be an empty string."

    # Ensure the value associated with the key is a dictionary
    value = input_dict[key]
    assert isinstance(value, dict), "The value must be a dictionary."

    # Return the dictionary associated with the empty string key
    return value


def get_liquid_variable_prefix(
        element_code_generation_config, 
        element_property_info
    ):
    if not element_code_generation_config.is_element_inside_block:
        return "section.settings"
    elif element_code_generation_config.is_element_inside_block and element_code_generation_config.should_css_be_defined_inside_block:
        return "block.settings"
    elif element_code_generation_config.is_element_inside_block and not element_code_generation_config.should_css_be_defined_inside_block:
        if element_property_info.shopify_schema_info.varies_across_blocks:
            return "block.settings"
        else:
            return "section.settings"
    else:
        assert False, "Unsupported configuration."

    raise ValueError("Error in function: get_liquid_variable_prefix")


def get_layout_property_variables(element_code_generation_config):
    device_specfic_variable_names = generate_device_specific_variable_names(
        element_code_generation_config, 
        property_field_type_value = element_level_properties.PropertyFieldType.LAYOUT_CONTROL_PROPERTY.value
    )
    if not device_specfic_variable_names:
        return None
    else:
        property_to_variable_mapping = validate_and_extract_device_agnostic_variable_mapping(device_specfic_variable_names)
        return property_to_variable_mapping


def get_styling_property_variables(element_code_generation_config, check_device_agnostic = True):
    device_specfic_variable_names = generate_device_specific_variable_names(
        element_code_generation_config, 
        property_field_type_value = element_level_properties.PropertyFieldType.CSS_PROPERTY.value
    )
    if not device_specfic_variable_names:
        return None
    else:
        if check_device_agnostic:
            property_to_variable_mapping = validate_and_extract_device_agnostic_variable_mapping(device_specfic_variable_names)
            return property_to_variable_mapping
        else:
            return device_specfic_variable_names


def get_content_property_variables(element_code_generation_config):
    device_specfic_variable_names = generate_device_specific_variable_names(
        element_code_generation_config, 
        property_field_type_value = element_level_properties.PropertyFieldType.CONTENT.value
    )
    if not device_specfic_variable_names:
        return None
    else:
        property_to_variable_mapping = validate_and_extract_device_agnostic_variable_mapping(device_specfic_variable_names)
        return property_to_variable_mapping


def validate_single_empty_key(input_dict):
    """
    Validates that the input dictionary has exactly one key, and that key is an empty string.

    Parameters:
        input_dict (dict): The dictionary to validate.

    Returns:
        bool: True if the dictionary meets the criteria, False otherwise.

    Raises:
        AssertionError: If the dictionary does not meet the validation criteria.
    """
    # Ensure the dictionary has exactly one key-value pair
    if len(input_dict) != 1:
        return False

    # Ensure the only key is an empty string
    key = next(iter(input_dict))
    if key == "":
        return True
    else:
        return False


def get_html_attribute_variables(element_code_generation_config):
    device_specfic_variable_names = generate_device_specific_variable_names(
        element_code_generation_config, 
        property_field_type_value = element_level_properties.PropertyFieldType.HTML_ATTRIBUTE.value
    )
    if validate_single_empty_key(device_specfic_variable_names):
        return device_specfic_variable_names[""]
    else:
        return device_specfic_variable_names