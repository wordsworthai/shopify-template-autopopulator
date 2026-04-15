from template_json_builder.models.schema_and_code import element_level_properties
from typing import Any, Dict, Union, List, Tuple
import re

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


def convert_to_select_options(options_list, separator="|"):
    """
    Converts a list of options into Shopify select options format.

    Args:
        options_list (list of str): List of options (e.g., "Roboto|400" or "none").
        separator (str): The separator used to split the value for label generation (default is "|").

    Returns:
        list of dict: List of Shopify select options with `value` and `label`.
    """
    result = []
    for option in options_list:
        if separator in option:
            # Handle case with separator (e.g., "Roboto|400")
            parts = option.split(separator)
            label = " ".join(parts).title()  # Create a human-readable label
        else:
            # Handle plain strings (e.g., "none")
            label = option.replace("_", " ").title()  # Replace underscores and capitalize
        
        # Append the formatted option
        result.append({
            "value": option,
            "label": label
        })
    return result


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


def get_default_value_by_schema_type(schema_type: str, default_value: Any) -> Any:
    """
    Returns the default value based on the Shopify schema field type.

    Args:
        schema_type (str): The Shopify schema field type.
        default_value (Any): The raw default value to process.

    Returns:
        Any: The processed default value for the given schema type.
    """
    if schema_type == element_level_properties.ShopifySchemaFieldType.RANGE.value:
        return float(default_value)
    elif schema_type == element_level_properties.ShopifySchemaFieldType.TEXT.value:
        if default_value.strip() == "":
            return None
        else:
            return default_value.strip()
    elif schema_type in {
        element_level_properties.ShopifySchemaFieldType.SELECT.value,
        element_level_properties.ShopifySchemaFieldType.RICHTEXT.value,
        element_level_properties.ShopifySchemaFieldType.COLOR.value,
        element_level_properties.ShopifySchemaFieldType.COLOR_BACKGROUND.value
    }:
        return default_value.strip()
    elif schema_type in {
        element_level_properties.ShopifySchemaFieldType.URL.value,
        element_level_properties.ShopifySchemaFieldType.IMAGE_PICKER.value,
        element_level_properties.ShopifySchemaFieldType.PRODUCT.value,
        element_level_properties.ShopifySchemaFieldType.VIDEO.value,
        element_level_properties.ShopifySchemaFieldType.HTML.value
    }:
        # These types do not support default values
        return None

    elif schema_type == element_level_properties.ShopifySchemaFieldType.CHECKBOX.value:
        return bool(default_value)
    else:
        raise ValueError(f"Unsupported schema type: {schema_type}")


def update_schema_metadata_fields(
        schema: Dict[str, Any], 
        schema_type: str, 
        metadata: Union[Dict[str, Any], List[str]],
        select_values_to_add = []
    ) -> None:
    """
    Updates the schema dictionary with metadata fields based on the Shopify schema field type.

    Args:
        schema (Dict[str, Any]): The schema dictionary to update.
        schema_type (str): The Shopify schema field type.
        metadata (Union[Dict[str, Any], List[str]]): Metadata to add to the schema.

    Raises:
        AssertionError: If required metadata fields are missing.
    """
    if schema_type == element_level_properties.ShopifySchemaFieldType.SELECT.value:
        assert isinstance(metadata, list) and len(metadata) > 0, "SELECT type requires non-empty list of options."
        schema["options"] = convert_to_select_options(metadata) + select_values_to_add

    elif schema_type == element_level_properties.ShopifySchemaFieldType.RANGE.value:
        assert isinstance(metadata, dict), "RANGE type requires metadata as a dictionary."
        assert "min" in metadata and "max" in metadata and "step" in metadata, \
            "RANGE metadata must include 'min', 'max', and 'step'."
        schema.update(metadata)
    else:
        assert metadata is None, f"Metadata must be None for schema type {schema_type}."


def _create_schema_helper(
    element_id: str,
    element_property_info: element_level_properties.ElementPropertyInfo,
    device: str = "",
    brand_metadata = None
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
    schema_open_field_name = generate_open_field_id_for_element_property_for_device(
        element_id,
        element_property_info,
        device=device
    )
    select_values_to_add = []
    if element_property_info.property_field_name == "font-family|font-weight":
        if brand_metadata and type(brand_metadata) == dict and "font_options" in brand_metadata:
            select_values_to_add = brand_metadata["font_options"]
    
    # Start building the schema definition
    device_suffix = get_device_suffix_for_schema_field_name(device)
    
    # Create label to be displayed in the editor.
    label = f"{element_property_info.property_field_name.replace('_', ' ').replace('-', ' ').title()}".strip()
    if device_suffix:
        label += f" ({device_suffix.replace('_', '').capitalize()})"

    schema = {
        "id": schema_open_field_name,
        "type": element_property_info.shopify_schema_info.shopify_schema_field_type,
        "label": label,
    }

    # Add the default value using the new function
    default_value = get_default_value_by_schema_type(
        schema_type = element_property_info.shopify_schema_info.shopify_schema_field_type, 
        default_value = element_property_info.shopify_schema_info.default
    )
    if default_value is not None:
        schema["default"] = default_value

    # Update metadata fields using the new function
    update_schema_metadata_fields(
        schema,
        element_property_info.shopify_schema_info.shopify_schema_field_type,
        element_property_info.shopify_schema_info.shopify_schema_field_metadata,
        select_values_to_add=select_values_to_add
    )

    return schema


def generate_element_property_schema_definition(
    element_id: str, 
    element_property_info: element_level_properties.ElementPropertyInfo,
    brand_metadata = None
) -> List[Dict[str, Any]]:
    does_property_differ_across_devices = element_property_info.styles_info.differ_across_devices
    assert does_property_differ_across_devices is not None

    device_list = get_device_list(does_property_differ_across_devices)
    schema_list = []

    for device in device_list:
        device_schema = _create_schema_helper(
            element_id, 
            element_property_info, 
            device=device,
            brand_metadata=brand_metadata
        )
        schema_list.append(device_schema)

    return schema_list