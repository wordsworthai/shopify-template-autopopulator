import random
import string
from template_json_builder.code_generator.template_json_generator import element_level_dummy_value_generation

def safe_merge_dict(master_dict, new_data, skip_conflicts=False):
    """
    Merges new_data into master_dict without key overlap.
    
    - Raises an error if any key in new_data exists in master_dict.
    - If skip_conflicts=True, conflicting keys are ignored.
    """
    for key, value in new_data.items():
        if key in master_dict:
            if skip_conflicts:
                continue  # skip the conflicting key
            else:
                raise ValueError(f"Key conflict: '{key}' already exists in master_dict.")
        master_dict[key] = value

    return master_dict


def merge_nested_blocks(master_dict, new_dict, skip_conflicts=False):
    """
    Merges new_dict into master_dict key-by-key.
    For nested dicts (e.g., block-type keys), it merges their inner dicts.
    
    - If skip_conflicts is True, conflicting keys are skipped.
    - If skip_conflicts is False, conflicting inner keys raise an error.
    """
    for block_key, new_block in new_dict.items():
        if block_key not in master_dict:
            # Add the entire block
            master_dict[block_key] = new_block.copy()
        else:
            # Merge inner dicts key-by-key
            master_block = master_dict[block_key]
            for setting_key, setting_value in new_block.items():
                if setting_key in master_block:
                    if skip_conflicts:
                        continue
                    else:
                        raise ValueError(f"Conflict: '{setting_key}' already exists in block '{block_key}'")
                master_block[setting_key] = setting_value

    return master_dict


def generate_block_id(length=8):
    """
    Generates a random block ID consisting of alphanumeric characters.

    Parameters:
        length (int): The length of the block ID. Default is 8.

    Returns:
        str: A random block ID.
    """
    characters = string.ascii_letters + string.digits
    block_id = ''.join(random.choices(characters, k=length))
    return block_id


def convert_to_blocks(input_dict):
    """
    Converts a dictionary with keys in the format (block_type, index) into a Shopify blocks format.

    Parameters:
        input_dict (dict): Dictionary where keys are tuples like (block_type, index) and values are block settings.

    Returns:
        list: List of blocks in Shopify format.
    """
    blocks_mapping = {}
    blocks_order = []

    for (block_type, index), settings in input_dict.items():
        block_id = block_type + "_" + generate_block_id()
        # Capitalize the block type to use as the name
        block_name = block_type.capitalize()
        
        # Create the block
        block = {
            "type": block_type,
            "name": block_name,
            "id": block_id,
            "settings": settings
        }
        blocks_mapping[block_id] = block
        blocks_order.append(block_id)
        
    return blocks_mapping, blocks_order


def generate_control_field_dummy_value(control_element):
    """
    Generate dummy values for control field elements.
    
    Args:
        control_element: The control variable element from section data
        
    Returns:
        Dict containing the control field name and dummy value
    """
    control_variables_data = control_element.element_data
    control_field_id = control_variables_data.element_id
    element_type = control_variables_data.element_type
    if element_type == 'layout_control_checkbox':
        dummy_value = True
    elif element_type == 'layout_control_select | image,video':
        dummy_value = "image"
    else:
        dummy_value = True
    
    return {control_field_id: dummy_value}


def generate_template_json(
        template_id, 
        template_data
    ):
    section_id_mapped_overview = {}
    for element in template_data.sections_overview:
        assert element.section_id not in section_id_mapped_overview
        section_id_mapped_overview[element.section_liquid_file_name] = element

    template_json = {
        "sections": {},
        "order": []
    }

    for section_id, section_data in template_data.sections_detail.items():
        overview = section_id_mapped_overview[section_id]
        section_settings = {}
        section_block_settings = {}

        for element in section_data.elements:
            if element.is_control_variable:
                control_field_dummy_value = generate_control_field_dummy_value(element)
                safe_merge_dict(section_settings, control_field_dummy_value, skip_conflicts=False)
                continue
            element_code_generation_data = element.element_data
            block_size = -1
            if element_code_generation_data.block_type is not None:
                if not overview.block_size:
                    block_size = 1
                else:
                    if element_code_generation_data.block_type in overview.block_size:
                        block_size = overview.block_size[element_code_generation_data.block_type]
                    else:
                        block_size = 1


            section_settings_default_value, block_type_index_to_default_value = element_level_dummy_value_generation.generate_element_level_dummy_value(
                element_code_generation_data, 
                block_size=block_size
            )
            safe_merge_dict(section_settings, section_settings_default_value, skip_conflicts=False)
            merge_nested_blocks(section_block_settings, block_type_index_to_default_value, skip_conflicts=False)

        block_mapping, block_order = convert_to_blocks(section_block_settings)

        output_json = {
            "type": f"{section_id}",
            "settings": section_settings,
            "blocks": block_mapping,
            "block_order": block_order
        }

        template_json["sections"][section_id] = output_json
        template_json["order"].append(section_id)

    return template_json
