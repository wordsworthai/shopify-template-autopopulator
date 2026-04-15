from template_json_builder.code_generator.template_json_generator import element_property_dummy_value_generation

def merge_dicts_unique(base_dict, new_dict):
    """
    Updates `base_dict` by merging `new_dict` into it without overwriting existing keys.
    Ensures that no conflicting keys exist between the two dictionaries.

    Parameters:
        base_dict (dict): The base dictionary to update.
        new_dict (dict): The dictionary to merge into the base.

    Returns:
        dict: The updated base dictionary.

    Raises:
        AssertionError: If there is a key conflict between `base_dict` and `new_dict`.
    """
    for key in new_dict.keys():
        assert key not in base_dict, f"Key conflict detected: '{key}' already exists in the base dictionary."

    base_dict.update(new_dict)
    return base_dict


def merge_nested_dict(base_dict, key, sub_dict):
    """
    Adds or updates a nested dictionary under the given key in the base dictionary.

    Parameters:
        base_dict (dict): The base dictionary containing nested dictionaries.
        key (str): The key for the nested dictionary in `base_dict`.
        sub_dict (dict): The dictionary to merge into the nested dictionary.

    Returns:
        dict: The updated base dictionary.

    Raises:
        AssertionError: If there is a key conflict in the nested dictionary.
    """
    # Ensure the key exists and initialize with an empty dictionary if needed.
    if key not in base_dict:
        base_dict[key] = {}

    # Merge `sub_dict` with the nested dictionary under `key`.
    for sub_key in sub_dict:
        assert sub_key not in base_dict[key], f"Key conflict detected: '{sub_key}' already exists under '{key}'."
        base_dict[key][sub_key] = sub_dict[sub_key]

    return base_dict



def generate_element_level_dummy_value(element_code_generation_config, block_size = -1):
    """
    Generates section and block-level default values for a given element.
    """
    section_settings_default_value = {}
    block_type_index_to_default_value = {}

    if not element_code_generation_config.is_element_inside_block:
        for element_property_info in element_code_generation_config.element_info.properties:
            dummy_property_value_map = element_property_dummy_value_generation.generate_element_property_dummy_value(
                element_code_generation_config.element_id, 
                element_code_generation_config.element_info.element_type,
                element_property_info
            )
            merge_dicts_unique(section_settings_default_value, dummy_property_value_map)
            
    elif element_code_generation_config.is_element_inside_block and element_code_generation_config.should_css_be_defined_inside_block:
        assert block_size > 0
        for element_property_info in element_code_generation_config.element_info.properties:
            for block_index in range(block_size):
                dummy_property_value_map = element_property_dummy_value_generation.generate_element_property_dummy_value(
                    element_code_generation_config.element_id, 
                    element_code_generation_config.element_info.element_type,
                    element_property_info
                )
                merge_nested_dict(
                    block_type_index_to_default_value, 
                    key = (element_code_generation_config.block_type, block_index), 
                    sub_dict = dummy_property_value_map
                )

    elif element_code_generation_config.is_element_inside_block and not element_code_generation_config.should_css_be_defined_inside_block:
        assert block_size > 0
        for element_property_info in element_code_generation_config.element_info.properties:
            if element_property_info.shopify_schema_info.varies_across_blocks:
                for block_index in range(block_size):
                    dummy_property_value_map = element_property_dummy_value_generation.generate_element_property_dummy_value(
                        element_code_generation_config.element_id, 
                        element_code_generation_config.element_info.element_type,
                        element_property_info
                    )
                    merge_nested_dict(
                        block_type_index_to_default_value, 
                        key = (element_code_generation_config.block_type, block_index), 
                        sub_dict = dummy_property_value_map
                    )
            else:
                dummy_property_value_map = element_property_dummy_value_generation.generate_element_property_dummy_value(
                    element_code_generation_config.element_id, 
                    element_code_generation_config.element_info.element_type,
                    element_property_info
                )
                merge_dicts_unique(
                    section_settings_default_value, 
                    dummy_property_value_map
                )
    
    return section_settings_default_value, block_type_index_to_default_value