from template_json_builder.code_generator.schema_generator import element_schema_generation
from template_json_builder.models.schema_and_code import section_schema_properties
from typing import Tuple, List, Dict


def generate_shopify_schema_entry_from_control_data(
        control_data: section_schema_properties.ControlVariablesData
) -> Tuple[List[dict], Dict[str, List[dict]]]:
    """
    Generates Shopify schema entries based on the provided ControlVariablesData.

    Parameters:
        control_data (ControlVariablesData): An instance of ControlVariablesData containing details about the control variable.

    Returns:
        Tuple[List[dict], Dict[str, List[dict]]]:
            - section_settings_schema: A list of section-level schema entries.
            - block_type_to_block_settings_schema: A dictionary mapping block types to their schema entries.

    Raises:
        ValueError: If the element type has an unsupported control type or invalid format.
    """
    # Initialize schema containers
    section_settings_schema = []
    block_type_to_block_settings_schema = {}

    # Extract values from control_data
    element_id = control_data.element_id
    element_type = control_data.element_type
    is_element_inside_block = control_data.is_element_inside_block
    block_type = control_data.block_type
    control_field_label = control_data.control_field_label or "Default Label"

    # Parse element_type (equivalent to the previous input_string)
    if "|" in element_type:
        control_type, options = element_type.split(" | ")
        options = [option.strip() for option in options.split(",")]
    else:
        control_type, options = element_type, None

    # Add header to schema for readability
    settings_schema = [
        {"type": "header", "content": element_schema_generation.process_header_content_for_readability(element_id)}
    ]

    # Create schema entry based on control type
    if control_type == "layout_control_checkbox":
        schema_entry = {
            "type": "checkbox",
            "id": element_id,
            "label": control_field_label,
            "default": False
        }
    elif control_type == "layout_control_select" and options:
        schema_entry = {
            "type": "select",
            "id": element_id,
            "label": control_field_label,
            "options": [{"value": option, "label": option.capitalize()} for option in options],
            "default": options[0] if options else None
        }
    else:
        raise ValueError(f"Unsupported control type or invalid element_type format: {element_type} in {element_id}.")

    # Append the schema entry
    settings_schema.append(schema_entry)

    # Assign schema to section or block based on the element's location
    if is_element_inside_block:
        block_type_to_block_settings_schema[block_type] = settings_schema
    else:
        section_settings_schema = settings_schema

    return section_settings_schema, block_type_to_block_settings_schema