from template_json_builder.code_generator.css_generator import element_property_css_rule_generator

def concat_css_properties(properties: list) -> str:
    """
    Concatenates CSS properties into a single CSS class string, separating conditional and non-conditional properties.

    Args:
        properties (list): List of CSS property strings.

    Returns:
        str: Concatenated CSS class string.
    """
    # Separate properties with and without conditions
    non_conditional_properties = []
    conditional_properties = []

    for rule_and_prop_field_type in properties:
        prop = rule_and_prop_field_type['rule']
        if prop.strip().startswith("{% if"):
            conditional_properties.append(prop)
        else:
            non_conditional_properties.append(prop)

    # Concatenate properties with \n as the separator
    css_class = "\n".join(non_conditional_properties)
    if conditional_properties:
        css_class += "\n\n" + "\n\n".join(conditional_properties)

    return css_class.strip() + "\n"


def generate_class_name(element_id: str, element_type: str) -> str:
    """
    Generates a CSS class name for a given element ID and type, indicating it is based on section settings.

    Args:
        element_id (str): The unique identifier for the element.
        element_type (str): The type of the element (e.g., "button", "text").

    Returns:
        str: A string representing the CSS class name in the format:
             .element_id_element_type_class_section
    """
    if not element_id or not element_type:
        raise ValueError("Both element_id and element_type must be non-empty strings.")

    # Normalize input strings to ensure they are valid CSS class name components
    normalized_element_id = element_id.strip().replace(" ", "_").lower()
    
    
    # The element id will be unique in a section; so normalized_element_id as a class name also works fine.
    # normalized_element_type = element_type.strip().replace(" ", "_").lower()

    # Generate the class name
    class_name = f"{normalized_element_id}_section_class"

    return class_name


def generate_block_class_name(element_id: str, element_type: str, block_name: str) -> str:
    """
    Generates a CSS class name for a given block-level element, including the element ID,
    type, block name, and a dynamic block ID placeholder.

    Args:
        element_id (str): The unique identifier for the element.
        element_type (str): The type of the element (e.g., "button", "text").
        block_name (str): The name of the block.

    Returns:
        str: A string representing the CSS class name in the format:
             .element_id_element_type_block_name_blockname_{{ block.id }}_block_class
    """
    if not element_id or not element_type or not block_name:
        raise ValueError("element_id, element_type, and block_name must be non-empty strings.")

    # Normalize input strings to ensure they are valid CSS class name components
    normalized_element_id = element_id.strip().replace(" ", "_").lower()
    # normalized_element_type = element_type.strip().replace(" ", "_").lower()
    normalized_block_name = block_name.strip().replace(" ", "_").lower()

    # Generate the class name using regular concatenation
    
    # "_" + normalized_element_type +
    class_name = (
        normalized_element_id +
        "_" + normalized_block_name +
        "_block_class"
    )

    return class_name


def wrap_in_liquid_loop(css_snippet, block_type):
    """
    Wraps a CSS snippet in a Liquid loop for generating CSS once for a block type.

    Parameters:
    - css_snippet (str): The CSS snippet to wrap.
    - block_type (str): The block type to match in the Liquid loop.

    Returns:
    - str: The wrapped Liquid code as a string.
    """
    liquid_code = (
        "{% assign is_first_match = false %}\n"
        "{% for block in section.blocks %}\n"
        "  {% if block.type == '" + block_type + "' and is_first_match == false %}\n"
        + element_property_css_rule_generator.indent_text(css_snippet, num_spaces = 4) + "\n"
        "    {% assign is_first_match = true %}\n"
        "  {% endif %}\n"
        "{% endfor %}"
    )
    return liquid_code


def wrap_in_liquid_loop_without_is_first(css_snippet, block_type):
    """
    Wraps a CSS snippet in a Liquid loop for generating CSS for each block of a specific type.

    Parameters:
    - css_snippet (str): The CSS snippet to wrap.
    - block_type (str): The block type to match in the Liquid loop.

    Returns:
    - str: The wrapped Liquid code as a string.
    """
    liquid_code = (
        "{% for block in section.blocks %}\n"
        "  {% if block.type == '" + block_type + "' %}\n"
        + element_property_css_rule_generator.indent_text(css_snippet, num_spaces = 4) + "\n"
        "  {% endif %}\n"
        "{% endfor %}"
    )
    return liquid_code