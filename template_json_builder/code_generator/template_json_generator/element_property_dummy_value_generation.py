from template_json_builder.models.schema_and_code import element_level_properties
from template_json_builder.code_generator.schema_generator import element_property_schema_generation
from template_json_builder.code_generator.template_json_generator import dummy_value_generator
from typing import Any, Dict, List


def _get_dummy_value_helper(
    element_id: str,
    element_type: str,
    element_property_info: element_level_properties.ElementPropertyInfo,
    device: str = ""
) -> Dict[str, Any]:
    """
    Helper function to create a single schema entry for a given device type.

    Args:
        element_id (str): Prefix for the property ID.
        element_property_info (ElementPropertyInfo): Element property information.
        device (str): Optional device suffix (e.g., "mobile", "tablet").

    Returns:
        Dict[str, Any]: The generated schema entry.
    """
    # Construct the property ID
    schema_open_field_name = element_property_schema_generation.generate_open_field_id_for_element_property_for_device(
        element_id,
        element_property_info,
        device=device
    )
    dummy_value = dummy_value_generator.generate_random_property_field_value(
        element_type = element_type,
        element_property_info = element_property_info
    )
    return {schema_open_field_name: dummy_value}


def generate_element_property_dummy_value(
    element_id: str, 
    element_type: str,
    element_property_info: element_level_properties.ElementPropertyInfo
) -> List[Dict[str, Any]]:
    does_property_differ_across_devices = element_property_info.styles_info.differ_across_devices
    assert does_property_differ_across_devices is not None

    device_list = element_property_schema_generation.get_device_list(does_property_differ_across_devices)
    response = {}

    for device in device_list:
        value_mapping = _get_dummy_value_helper(element_id, element_type, element_property_info, device=device)
        response.update(value_mapping)

    return response