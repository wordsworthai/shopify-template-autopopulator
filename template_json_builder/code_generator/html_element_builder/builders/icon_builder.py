
from template_json_builder.code_generator.html_element_builder import element_builder_utils
from template_json_builder.code_generator.html_element_builder import element_builder_constants
from pathlib import Path
from template_json_builder.models.schema_and_code.generation import liquid_code_generation


def generate_icon_html(
    icon_svg_text: str,
    icon_url: str,
    icon_width: str,
    icon_height: str,
    icon_class: str,
    element_id: str,
    block_type: str,
    icon_alt_text_var: str,
    asset_mapper=None
) -> liquid_code_generation.ElementLevelLiquidCode:
    """
    Generates Liquid code for rendering an icon with optional CSS class.

    Args:
        icon_var: Liquid variable for the icon (e.g., section.settings.icon)
        icon_class: CSS class string to apply to the icon
        snippet_name: Name of the snippet file (default: main_icon)

    Returns:
        An ElementLevelLiquidCode object containing the render call and snippet.
    """
    base_dir = Path(__file__).resolve().parent

    # Try to get snippet content from asset mapper first, then fallback to file system
    snippet_content = None
    snippet_filename = "main_icon.liquid"
    
    if asset_mapper:
        snippet_content = asset_mapper.get_asset_content(snippet_filename)
    
    # Fallback to file system if not found in asset mapper
    if snippet_content is None:
        snippet_path = base_dir / "core_element_snippet_renders" / snippet_filename
        if snippet_path.exists():
            with open(snippet_path, "r") as file:
                snippet_content = file.read()
        else:
            raise FileNotFoundError(f"Snippet file not found: {snippet_path}")

    block_type_liquid = "'" + block_type + "'" if block_type is not None else "'wwai_base_settings'"
    block_index_liquid = "forloop.index0" if block_type is not None else "-1"

    liquid_code = (
        "{%- render '" + 'main_icon' + "',\n"
        "   icon_svg_text: " + icon_svg_text + ",\n"
        "   icon_url: " + icon_url + ",\n"
        "   icon_width: " + icon_width + ",\n"
        "   icon_height: " + icon_height + ",\n"
        "   icon_class: '" + icon_class + "',\n"
        "   aria_label: " + icon_alt_text_var + ",\n"
        "   loading: '" + 'lazy' + "',\n"
        "   element_id: '" + element_id + "',\n"
        "   block_type: " + block_type_liquid + ",\n"
        "   block_index: " + block_index_liquid + "\n"
        "-%}"
    )

    return liquid_code_generation.ElementLevelLiquidCode(
        liquid_code=liquid_code,
        snippets={'main_icon': snippet_content},
        js_assets={},
        css_assets={},
        element_type="icon"
    )


def create_element(element_code_generation_config, class_names, asset_mapper=None):
    """
    Fetches and cleans an SVG file based on the given key and returns the SVG as a string with the specified class names.

    Parameters:
        class_names (list): The CSS classes to add to the <svg> element.
        element_code_generation_config:

    Returns:
        str: The cleaned SVG content as a string.

    Raises:
        ValueError: If the key does not exist in the mapping.
    """

    # Fetch HTML attribute variables
    html_attribute_var_mapping = element_builder_utils.get_html_attribute_variables(
        element_code_generation_config
    )

    styling_property_var_mapping = element_builder_utils.get_styling_property_variables(
        element_code_generation_config,
        check_device_agnostic=False
    )

    icon_svg_text = html_attribute_var_mapping[element_builder_constants.ICON_SRC_SVG_TEXT]
    icon_url = html_attribute_var_mapping[element_builder_constants.ICON_SRC_URL]
    icon_width = styling_property_var_mapping[element_builder_constants.MOBILE_LABEL][element_builder_constants.ICON_WIDTH]
    icon_height = styling_property_var_mapping[element_builder_constants.MOBILE_LABEL][element_builder_constants.ICON_HEIGHT]

    # Ada compliance related variables.
    icon_alt_text_var = html_attribute_var_mapping.get(
        element_builder_constants.ICON_ALT_TEXT_VAR_LABEL
    )
    if not icon_alt_text_var:
        raise KeyError(f"Icon alt text var '{element_builder_constants.ICON_ALT_TEXT_VAR_LABEL}' not found.")

    # Concatenate class names
    concat_class_name = " ".join(class_names)

    return generate_icon_html(
        icon_svg_text = icon_svg_text,
        icon_url = icon_url,
        icon_width = icon_width,
        icon_height = icon_height,
        icon_class = concat_class_name,
        element_id = element_code_generation_config.element_id,
        block_type = element_code_generation_config.block_type,
        icon_alt_text_var = icon_alt_text_var,
        asset_mapper = asset_mapper
    )