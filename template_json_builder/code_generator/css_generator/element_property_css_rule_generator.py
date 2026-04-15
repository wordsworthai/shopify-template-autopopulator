from template_json_builder.models.schema_and_code import element_level_properties
from template_json_builder.code_generator.schema_generator import element_property_schema_generation
from typing import Any, Dict, Union, List, Tuple

def _generate_transform_rule(section_settings_prefix: str, schema_open_field_name: str) -> str:
    """Generate the CSS rule for transform with rotation."""
    return (
        "transform: rotate(" +
        "{{ " + section_settings_prefix + "." + schema_open_field_name + " }}deg);\n"
    )


def _generate_font_family_and_weight_rule(section_settings_prefix: str, schema_open_field_name: str) -> str:
    """Generate the CSS rules for font-family and font-weight."""
    return (
        "font-family: {{ " + section_settings_prefix + "." + schema_open_field_name + " | split: '|' | first }};\n" +
        "font-weight: {{ " + section_settings_prefix + "." + schema_open_field_name + " | split: '|' | last }};\n"
    )


def _generate_background_rule(section_settings_prefix: str, schema_open_field_name: str, property_value_unit: str) -> str:
    """Generate the CSS rule for background property."""
    css_rule = "background: {{ " + section_settings_prefix + "." + schema_open_field_name + " }}"
    css_rule += property_value_unit + ";\n" if property_value_unit else ";\n"
    return css_rule


def _generate_general_rule(
    section_settings_prefix: str, schema_open_field_name: str, property_field_name: str, property_value_unit: str
) -> str:
    """Generate a general CSS rule for properties."""
    css_rule = property_field_name + ": {{ " + section_settings_prefix + "." + schema_open_field_name + " }}"
    css_rule += property_value_unit + ";\n" if property_value_unit else ";\n"
    return css_rule


def indent_text(text: str, num_spaces: int) -> str:
    """
    Adds the specified number of spaces before each line in the given string.

    Args:
        text (str): The input string to indent.
        num_spaces (int): The number of spaces to add before each line.

    Returns:
        str: The indented string, preserving any trailing newline characters.
    """
    prefix = " " * num_spaces
    lines = text.splitlines(keepends=True)  # Retain newline characters
    return "".join(prefix + line for line in lines)


def generate_css_rule(
    section_settings_prefix: str,
    schema_open_field_name: str,
    property_field_name: str,
    property_value_unit: str = None,
) -> str:
    """
    Dynamically generates a CSS rule for use in Liquid.

    Args:
        section_settings_prefix (str): The prefix for the settings in Liquid (e.g., "my_settings").
        schema_open_field_name (str): The schema open field name for the property.
        property_field_name (str): The name of the CSS property to generate.
        property_value_unit (str, optional): The unit for the CSS property value.

    Returns:
        str: A string representing the generated CSS rule.
    """
    property_field_name_to_use = property_field_name
    if property_field_name_to_use.endswith(":hover"):
        property_field_name_to_use = property_field_name_to_use[:-len(":hover")]

    if property_field_name_to_use == "transform" and property_value_unit == "deg":
        return _generate_transform_rule(section_settings_prefix, schema_open_field_name)
    elif property_field_name_to_use == "font-family|font-weight":
        return _generate_font_family_and_weight_rule(section_settings_prefix, schema_open_field_name)
    elif property_field_name_to_use == "background-color":
        return _generate_background_rule(section_settings_prefix, schema_open_field_name, property_value_unit)
    else:
        return _generate_general_rule(
            section_settings_prefix, 
            schema_open_field_name, 
            property_field_name_to_use, 
            property_value_unit
        )


def generate_condition_for_css_property(
    section_settings_prefix: str, 
    schema_open_field_name: str, 
    schema_field_type: str, 
    default_value: str
) -> str:
    """
    Generates a conditional Liquid statement based on the schema field type and default value.

    Args:
        section_settings_prefix (str): The prefix for the settings in Liquid (e.g., "my_settings").
        schema_open_field_name (str): The property field name.
        schema_field_type (str): The type of the schema field (e.g., "range", "text", "color").
        default_value (str): The default value for the property.

    Returns:
        str: A Liquid conditional statement as a string.
    """
    # Define lambdas for each condition type
    boolean_condition = lambda: "{% if " + section_settings_prefix + "." + schema_open_field_name + " %}"
    string_condition = lambda: "{% if " + section_settings_prefix + "." + schema_open_field_name + " != \"" + str(default_value) + "\" %}"
    numerical_condition = lambda: "{% if " + section_settings_prefix + "." + schema_open_field_name + " != " + str(default_value) + " %}"

    # Define mapping of field types to condition lambdas
    condition_templates = {
        "checkbox": boolean_condition,
        "range": numerical_condition,
        "richtext": string_condition,
        "text": string_condition,
        "select": string_condition,
        "color": string_condition,
        "color_background": string_condition,
        "url": string_condition,
        "image_picker": string_condition,
        "video": string_condition,
        "product": string_condition,
    }

    # Check if the schema_field_type is supported
    if schema_field_type not in condition_templates:
        raise ValueError(f"Unknown schema_field_type: {schema_field_type}")

    # Generate and return the condition using the appropriate lambda
    return condition_templates[schema_field_type]() + "\n"


def _create_css_rule_helper(
    section_settings_prefix: str, 
    element_id: str,
    element_property_info: element_level_properties.ElementPropertyInfo,
    device: str = ""
) -> str:
    """
    Helper for creating CSS rule for a given property field name.

    Args:
        section_settings_prefix (str): The prefix for the settings in Liquid (e.g., "my_settings").
        element_id (str): The ID of the element.
        element_property_info (ElementPropertyInfo): Information about the element's property.
        device (str, optional): The device type (e.g., "mobile", "desktop"). Defaults to "".

    Returns:
        str: Generated CSS rule in Liquid format.
    """
    # Construct the property ID
    schema_open_field_name = element_property_schema_generation.generate_open_field_id_for_element_property_for_device(
        element_id,
        element_property_info,
        device=device
    )

    # Add the default value, which was added in the schema.
    default_value = element_property_schema_generation.get_default_value_by_schema_type(
        schema_type=element_property_info.shopify_schema_info.shopify_schema_field_type, 
        default_value=element_property_info.shopify_schema_info.default
    )

    css_liquid_code = ""
    num_spaces_css = 0

    # Wrap in the conditional if the property is not mandatory
    if not element_property_info.styles_info.must_have:
        # Default value should be set, if we are gonna compare for conditional css.
        assert default_value is not None, ("None default value for: ", element_property_info.property_field_name)
        css_liquid_code += generate_condition_for_css_property(
            section_settings_prefix=section_settings_prefix, 
            schema_open_field_name=schema_open_field_name, 
            schema_field_type=element_property_info.shopify_schema_info.shopify_schema_field_type, 
            default_value=default_value
        )
        num_spaces_css = 2
    
    
    # Generate the CSS rule
    # Indent the rule, if its inside an if condition.
    css_liquid_code += indent_text(
        generate_css_rule(
            section_settings_prefix=section_settings_prefix,
            schema_open_field_name=schema_open_field_name,
            property_field_name=element_property_info.property_field_name,
            property_value_unit=element_property_info.styles_info.property_value_unit,
        ), 
        num_spaces = num_spaces_css
    )

    # Close the conditional if the property is not mandatory
    if not element_property_info.styles_info.must_have: 
        css_liquid_code += "{% endif %}\n"
    
    # Remove any new lines here, we will add newlines later, when we combine css of different properties of an element.
    return css_liquid_code.strip()

    
def generate_element_property_css_rule(
    section_settings_prefix: str, 
    element_id: str, 
    element_property_info: element_level_properties.ElementPropertyInfo
) -> List[Dict[str, Any]]:
    if element_property_info.styles_info.property_field_type not in [
        element_level_properties.PropertyFieldType.CSS_PROPERTY.value, 
        element_level_properties.PropertyFieldType.CSS_PROPERTY_HOVER.value
    ]:
        return None

    does_property_differ_across_devices = element_property_info.styles_info.differ_across_devices
    assert does_property_differ_across_devices is not None

    device_list = element_property_schema_generation.get_device_list(does_property_differ_across_devices)
    
    device_specific_css_rule = {}
    for device in device_list:
        device_specific_css_rule[device] = _create_css_rule_helper(
            section_settings_prefix, 
            element_id, 
            element_property_info, 
            device=device
        )
        

    return device_specific_css_rule