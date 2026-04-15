from typing import List
import re
from template_json_builder.models.schema_and_code import element_level_properties
from template_json_builder.models.schema_and_code.element_level_properties import ElementType

MOBILE = "mobile"
DESKTOP = "desktop"

DEVICE_SUFFIX_MAP = {
    "": "",
    "mobile": "_mobile",
    "desktop": "_desktop"
}

def get_device_list(differ_across_devices: bool) -> List[str]:
    return [MOBILE, DESKTOP] if differ_across_devices else [""]

def get_device_suffix_for_schema_field_name(device: str) -> str:
    try:
        return DEVICE_SUFFIX_MAP[device]
    except KeyError:
        raise ValueError(f"Unsupported device type: {device}")


def generate_open_field_id_for_element_property_for_device(
    element_id: str, 
    element_property_info: element_level_properties.ElementPropertyInfo,
    device: str
) -> str:
    """
    Generates a sanitized open field ID for a given element property and device type.

    Args:
        element_id (str): The element ID prefix.
        element_property_info (ElementPropertyInfo): The element property information.
        device (str): The device type (e.g., 'mobile', 'desktop').

    Returns:
        str: A valid, sanitized schema open field name.
    """
    device_suffix = get_device_suffix_for_schema_field_name(device)
    
    # Combine the element_id, property field name, and device suffix
    raw_field_name = f"{element_id}_{element_property_info.property_field_name.lower()}{device_suffix}"
    
    # Sanitize the field name
    sanitized_field_name = re.sub(r"[|:\\-]", "_", raw_field_name)  # Replace invalid characters with "_"
    sanitized_field_name = re.sub(r"[^a-zA-Z0-9_]", "", sanitized_field_name)  # Remove all non-alphanumeric characters except "_"
    sanitized_field_name = re.sub(r"_+", "_", sanitized_field_name)  # Collapse multiple underscores into a single underscore
    sanitized_field_name = sanitized_field_name.strip("_")  # Remove leading/trailing underscores
    
    return sanitized_field_name


def should_skip_property(element_type, property_name, add_content_open_field):
    """
    Determines if a property should be skipped based on the element type and configuration.
    """
    skip_conditions = {
        ElementType.TEXT.value: ['text-content'],
        ElementType.IMAGE.value: ['src'],
        ElementType.BUTTON.value: ['href']
    }

    return (
        not add_content_open_field and
        property_name in skip_conditions.get(element_type, [])
    )
