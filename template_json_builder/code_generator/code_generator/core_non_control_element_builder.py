from template_json_builder.models.schema_and_code.generation import element_creation
from template_json_builder.models.schema_and_code import element_level_properties
from template_json_builder.code_generator.schema_generator import element_schema_generation
from template_json_builder.code_generator.css_generator import element_css_rule_generator
from template_json_builder.code_generator.css_generator import element_css_rule_generator_utils
from template_json_builder.code_generator.html_element_builder import element_builder
from template_json_builder.code_generator.code_generator import default_element_code


def generate_css_placeholders(class_names: list[str], suffix: str, class_prefix = "", block_type = "") -> dict[str, str]:
    """
    Generates a mapping of CSS class names to CSS templates, with mobile as the base
    and desktop styles defined responsively.

    Args:
        class_names (list[str]): A list of class names to generate placeholders for.
        suffix (str): A suffix to add to each class name.

    Returns:
        dict[str, str]: A dictionary mapping CSS class names to their corresponding CSS templates.
    """
    css_mapping = {}

    for class_name in class_names:
        is_class_name_at_block_level = class_name.endswith('block_class')
        # Append the custom suffix to the class name
        if suffix:
            custom_class_name = f"{class_name}_{suffix}"
        else:
            custom_class_name = f"{class_name}"

        if is_class_name_at_block_level:
            class_prefix = class_prefix + " ." + block_type + "-{{ block.id }}"

        # Create the CSS template with mobile as the base and desktop as a responsive block
        css_template = f"""
/* Base styles for {custom_class_name} (Mobile first) */
{class_prefix} .{custom_class_name} {{
    /* Add custom mobile styles here */
}}

/* Responsive styles for larger screens (Desktop) */
@media (min-width: 769px) {{
    {class_prefix} .{custom_class_name} {{
        /* Add custom desktop styles here */
    }}
}}
"""
        # Add to the mapping
        css_mapping[custom_class_name] = css_template.strip()

    return css_mapping


def get_element_type_for_css_class(css_class_name, element_type_mapped_to_css_classes):
    for element_type, css_class_name_list in element_type_mapped_to_css_classes.items():
        if css_class_name in css_class_name_list:
            return element_type
    return None


def generate_css_placeholders_with_blocks(class_names: list[str], suffix: str, block_type: str, class_prefix="", element_type_mapped_to_css_classes = {}) -> str:
    css_mapping = generate_css_placeholders(class_names, suffix, class_prefix = class_prefix, block_type = block_type)
    
    custom_css_classname_list = []
    css_str_list = []
    for css_class_name , css_class_template in css_mapping.items():
        element_type = get_element_type_for_css_class(css_class_name, element_type_mapped_to_css_classes)
        assert element_type is not None, ("Classame missing in the mapping {0}".format(css_class_name))
        if element_type not in [element_level_properties.ElementType.CONTAINER.value, element_level_properties.ElementType.TAG_CONTAINER.value, element_level_properties.ElementType.OUTER_CONTAINER.value]:
            continue
        custom_css_classname_list.append(css_class_name)
        # this is a class name defined at block level if it ends with suffix block_class.
        if css_class_name.endswith('block_class'):
            wrapped_css_template = element_css_rule_generator_utils.wrap_in_liquid_loop_without_is_first(
                css_class_template,
                block_type
            )
            css_str_list.append(wrapped_css_template)
        else:
            css_str_list.append(css_class_template)
    
    return custom_css_classname_list, "\n".join(css_str_list)



def generate_html_code_for_element(
    element_code_generation_config,
    css_class_names,
    asset_mapper=None
) -> str:
    """
    Generates the HTML code for an element, optionally wrapping it in a Liquid loop if it is inside a block.

    Args:
        element_code_generation_config: The configuration object for the element, containing generation details.
        css_class_names: A list or string of CSS class names to apply to the element.
        asset_mapper: Optional pre-loaded asset mapper instance.

    Returns:
        str: The generated HTML code for the element, optionally wrapped in a Liquid loop.
    """
    # Generate the base HTML code for the element
    html_code = element_builder.create_element(
        element_code_generation_config,
        css_class_names,
        asset_mapper=asset_mapper
    )

    # Wrap in a Liquid loop if the element is inside a block
    if element_code_generation_config.is_element_inside_block:
        html_code.is_element_inside_block = element_code_generation_config.is_element_inside_block
        html_code.block_type = element_code_generation_config.block_type

    return html_code


def build_core_non_control_element(
    element_data,
    class_prefix: str = ".section-{{ section.id }}",
    bypass_element_code_creation = False,
    brand_metadata = {},
    asset_mapper=None
) -> element_creation.ElementCreationResult:
    """
    Processes a core non control element to generate schema, CSS, custom CSS placeholders, and other artifacts.

    Args:
        element_data: The data object for the element being processed.
        class_prefix (str): The prefix for CSS class names.

    Returns:
        ElementCreationResult: Encapsulates all the generated artifacts for the element.
    """
    # Generate element-level schema
    section_settings_schema, block_type_to_block_settings_schema = element_schema_generation.generate_element_level_schema(
        element_data,
        brand_metadata
    )

    # Generate CSS for the element
    css_class_names, css_strings_output, element_type_mapped_to_css_classes = element_css_rule_generator.generate_css_for_element(
        element_data,
        class_prefix=class_prefix
    )

    # Generate custom CSS placeholders if there are CSS class names
    custom_css_class_list = []
    custom_css_string = ""
    if css_class_names:
        # When generating css classes, lets use the same name for the slot as the original classname.
        custom_css_class_list, custom_css_string = generate_css_placeholders_with_blocks(
            css_class_names,
            suffix="",
            block_type=element_data.block_type,
            class_prefix=class_prefix,
            element_type_mapped_to_css_classes = element_type_mapped_to_css_classes
        )

    # Attempt to generate HTML code
    if not bypass_element_code_creation:
        html_code = generate_html_code_for_element(
            element_data,
            list(set(css_class_names + custom_css_class_list)),
            asset_mapper=asset_mapper
        )
    else:
        html_code = default_element_code.get_default_element_liquid_code()

    # JS code generation can be added here if needed
    js_code = None

    # Return all results encapsulated in a dataclass
    return element_creation.ElementCreationResult(
        section_settings_schema=section_settings_schema,
        block_type_to_block_settings_schema=block_type_to_block_settings_schema,
        css_class_names=css_class_names,
        css_strings_output=css_strings_output,
        custom_css_string=custom_css_string,
        custom_css_class_list=custom_css_class_list,
        html_code=html_code.model_dump(),
        js_code=js_code
    )
