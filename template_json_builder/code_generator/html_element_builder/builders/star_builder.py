from template_json_builder.code_generator.html_element_builder.builders import icon_builder
from template_json_builder.code_generator.html_element_builder import element_builder_utils
from template_json_builder.code_generator.html_element_builder import element_builder_constants
from pathlib import Path
from template_json_builder.models.schema_and_code.generation import liquid_code_generation

def generate_star_html(
    rating_var: str,
    fill_color_var: str,
    stop_color_var: str,
    stroke_var: str,
    width_var: str,
    height_var: str,
    custom_svg: str,
    custom_half_svg: str,
    custom_empty_svg: str,
    custom_svg_url: str,
    custom_half_svg_url: str,
    custom_empty_svg_url: str,
    star_class: str,
    element_id: str,
    block_type: str,
    asset_mapper=None
) -> liquid_code_generation.ElementLevelLiquidCode:
    """
    Generate Liquid render code for star rating widget.

    Args:
        rating_var: Liquid variable representing the rating
        fill_color_var: Liquid variable for the fill color
        stop_color_var: Liquid variable for the stop color
        stroke_var: Liquid variable for stroke
        width_var: Liquid variable for width
        height_var: Liquid variable for height
        custom_svg, custom_half_svg, custom_empty_svg: Raw SVG inputs
        custom_svg_url, custom_half_svg_url, custom_empty_svg_url: URL-based SVG inputs
        star_class: CSS class
        element_id: Unique element ID
        block_type: 'section' or 'block' context for dynamic ID assignment

    Returns:
        An ElementLevelLiquidCode object containing render code and the snippet content.
    """
    base_dir = Path(__file__).resolve().parent

    # Try to get snippet content from asset mapper first, then fallback to file system
    snippet_content = None
    snippet_filename = "main_star.liquid"
    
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

    is_block_context = block_type is not None 
    # Construct star_id: "{{ 'element-id' | append: '-' | append: block.id }}"
    star_id_liquid = (
        f"'{element_id}' | append: '-' | append: block.id"
        if is_block_context else
        f"'{element_id}' | append: '-' | append: section.id"
    )

    # Avoid f-strings to preserve Liquid syntax
    liquid_code = (
        "{% assign id_var = " + star_id_liquid + " %}\n"
        "{% assign id_aria_var = " + rating_var + " | append: ' out of 5 stars.' %}\n"
        "{%- render 'main_star',\n"
        "   star_rating: " + rating_var + ",\n"
        "   star_id: id_var,\n"
        "   star_class: '" + star_class + "',\n"
        "   star_color: " + fill_color_var + ",\n"
        "   star_stroke: " + stroke_var + ",\n"
        "   star_stop_color: " + stop_color_var + ",\n"
        "   star_width: " + width_var + ",\n"
        "   star_height: " + height_var + ",\n"
        "   custom_svg: " + custom_svg + ",\n"
        "   custom_half_svg: " + custom_half_svg + ",\n"
        "   custom_empty_svg: " + custom_empty_svg + ",\n"
        "   custom_svg_url: " + custom_svg_url + ",\n"
        "   custom_half_svg_url: " + custom_half_svg_url + ",\n"
        "   custom_empty_svg_url: " + custom_empty_svg_url + ",\n"
        "   aria_label: id_aria_var,\n"
        "   element_id: '" + element_id + "',\n"
        "   block_type: " + block_type_liquid + ",\n"
        "   block_index: " + block_index_liquid + "\n"
        "-%}"
    )

    return liquid_code_generation.ElementLevelLiquidCode(
        liquid_code=liquid_code,
        snippets={"main_star": snippet_content},
        js_assets={},  # Add if needed
        css_assets={}  # Add if needed
    )


def create_element(element_code_generation_config, class_names, asset_mapper=None):
    """
    Generates the HTML for a star rating element based on the element code generation config and class names.

    Parameters:
        element_code_generation_config (object): Configuration object containing content property variables.
        class_names (list): List of CSS class names to apply to the stars.

    Returns:
        str: The generated HTML string for the star rating element.

    Raises:
        KeyError: If the required content property variable is not found in the mapping.
        ValueError: If class_names is empty.
    """
    # Validate class_names
    if not class_names:
        raise ValueError("Class names list cannot be empty.")

    # Fetch content property variable mapping
    content_property_var_mapping = element_builder_utils.get_content_property_variables(
        element_code_generation_config
    )
    styling_property_var_mapping = element_builder_utils.get_styling_property_variables(
        element_code_generation_config,
        check_device_agnostic=False
    )
    html_property_var_mapping = element_builder_utils.get_html_attribute_variables(
        element_code_generation_config
    )

    rating_var = content_property_var_mapping[element_builder_constants.STAR_RATING_VAR_LABEL]

    custom_svg = html_property_var_mapping[element_builder_constants.STAR_CUSTOM_SVG_VAR_LABEL]
    custom_svg_url = html_property_var_mapping[element_builder_constants.STAR_CUSTOM_SVG_URL_VAR_LABEL]
    custom_half_svg	= html_property_var_mapping[element_builder_constants.STAR_CUSTOM_HALF_SVG_VAR_LABEL]
    custom_half_svg_url	= html_property_var_mapping[element_builder_constants.STAR_CUSTOM_HALF_SVG_URL_VAR_LABEL]
    custom_empty_svg = html_property_var_mapping[element_builder_constants.STAR_CUSTOM_EMPTY_SVG_VAR_LABEL]
    custom_empty_svg_url = html_property_var_mapping[element_builder_constants.STAR_CUSTOM_EMPTY_SVG_URL_VAR_LABEL]
    
    star_color = html_property_var_mapping[element_builder_constants.STAR_FILL_COLOR_VAR_LABEL]
    star_stop_color = html_property_var_mapping[element_builder_constants.STAR_STOP_FILL_COLOR_VAR_LABEL]

    # The width and height are passed to reduce the layout shift.
    # We pass one of desktop or mobile width and height. The exact width and height will be set via 
    # media queries.
    
    # Add error handling for missing styling properties
    try:
        _ = styling_property_var_mapping[element_builder_constants.MOBILE_LABEL][element_builder_constants.STAR_WIDTH]
        _ = styling_property_var_mapping[element_builder_constants.MOBILE_LABEL][element_builder_constants.STAR_HEIGHT]
    except KeyError as e:
        missing_key = str(e).strip("'")
        available_keys = list(styling_property_var_mapping.keys())
        raise KeyError(
            f"Missing '{missing_key}' key in styling_property_var_mapping. "
            f"Available keys: {available_keys}. "
            f"Full mapping structure: {styling_property_var_mapping}"
        ) from e

    try:
        star_width_desktop = styling_property_var_mapping[element_builder_constants.DESKTOP_LABEL][element_builder_constants.STAR_WIDTH]
        star_height_desktop = styling_property_var_mapping[element_builder_constants.DESKTOP_LABEL][element_builder_constants.STAR_HEIGHT]
    except KeyError as e:
        missing_key = str(e).strip("'")
        available_keys = list(styling_property_var_mapping.keys())
        raise KeyError(
            f"Missing '{missing_key}' key in styling_property_var_mapping. "
            f"Available keys: {available_keys}. "
            f"Full mapping structure: {styling_property_var_mapping}"
        ) from e

    try:
        star_stroke = styling_property_var_mapping[element_builder_constants.EMPTY_LABEL][element_builder_constants.STAR_STROKE]
    except KeyError as e:
        missing_key = str(e).strip("'")
        available_keys = list(styling_property_var_mapping.keys())
        raise KeyError(
            f"Missing '{missing_key}' key in styling_property_var_mapping. "
            f"Available keys: {available_keys}. "
            f"Full mapping structure: {styling_property_var_mapping}"
        ) from e

    # Generate and return the star rating HTML
    return generate_star_html(
        rating_var=rating_var,
        fill_color_var=star_color,
        stop_color_var=star_stop_color,
        stroke_var = star_stroke,
        width_var = star_width_desktop,
        height_var = star_height_desktop,
        custom_svg = custom_svg,
        custom_half_svg = custom_half_svg,
        custom_empty_svg = custom_empty_svg,
        custom_svg_url = custom_svg_url,
        custom_half_svg_url = custom_half_svg_url,
        custom_empty_svg_url = custom_empty_svg_url,
        star_class=" ".join(class_names),
        element_id = element_code_generation_config.element_id,
        block_type = element_code_generation_config.block_type,
        asset_mapper = asset_mapper
    )