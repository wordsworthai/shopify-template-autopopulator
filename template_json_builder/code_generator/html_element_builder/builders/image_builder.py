from template_json_builder.code_generator.html_element_builder import element_builder_utils
from template_json_builder.code_generator.html_element_builder import element_builder_constants
from pathlib import Path
from template_json_builder.models.schema_and_code.generation import liquid_code_generation


def generate_image_block(
    web_img_var: str,
    mob_img_var: str,
    img_class: str,
    lazy_loading_var: str,
    fetchpriority_var: str,
    alt_text_var: str,
    element_id: str,
    block_type: str,
    asset_mapper=None
) -> liquid_code_generation.ElementLevelLiquidCode:
    """
    Generates the Liquid code and snippet for an image block using the `main_image` snippet.
    Uses string concatenation to avoid conflicts with Liquid syntax.

    Args:
        web_img_var: Liquid variable for desktop image.
        mob_img_var: Liquid variable for mobile image.
        img_class: CSS class to be applied to the image.
        lazy_loading_var: Liquid value for the loading attribute.
        fetchpriority_var: Liquid value for the fetch priority attribute.
        alt_text_var: Liquid value for the alt text.
        element_id: Unique element identifier for data attribute.
        block_type: The type of block. If None, uses section default.

    Returns:
        ElementLevelLiquidCode containing the snippet and its render call.
    """
    base_dir = Path(__file__).resolve().parent

    # Try to get snippet content from asset mapper first, then fallback to file system
    snippet_content = None
    snippet_filename = "main_image.liquid"
    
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

    # Use string concat to avoid Liquid parsing issues
    liquid_code = (
        "{%- render 'main_image',\n"
        "   desktop_src: " + web_img_var + ",\n"
        "   mobile_src: " + mob_img_var + ",\n"
        "   class: '" + img_class + "',\n"
        "   alt: " + alt_text_var + ",\n"
        "   loading: " + lazy_loading_var + ",\n"
        "   fetchpriority: " + fetchpriority_var + ",\n"
        "   desktopSize: '" + "50vw" + "',\n"
        "   mobileSize: '" + "50vw" + "',\n"
        "   decoding: '" + "async" + "',\n"
        "   element_id: '" + element_id + "',\n"
        "   block_type: " + block_type_liquid + ",\n"
        "   block_index: " + block_index_liquid + "\n"
        "-%}"
    )

    return liquid_code_generation.ElementLevelLiquidCode(
        liquid_code=liquid_code,
        snippets={"main_image": snippet_content},
        js_assets={}
    )


def create_element(element_code_generation_config, class_names, asset_mapper=None):
    """
    Generates the responsive image HTML for the given element configuration and class names.

    Parameters:
        element_code_generation_config (object): Configuration object containing content property variables.
        class_names (list): List of CSS class names to apply to the image.

    Returns:
        str: The generated responsive image HTML.

    Raises:
        KeyError: If any required attribute is missing in the configuration.
        ValueError: If class_names is empty.
    """
    # Validate class_names
    if not class_names:
        raise ValueError("Class names list cannot be empty.")

    # Fetch HTML attribute variables
    html_attribute_var_mapping = element_builder_utils.get_html_attribute_variables(
        element_code_generation_config
    )
    
    # Extract desktop image variables
    desktop_image_var = html_attribute_var_mapping[element_builder_constants.DESKTOP_LABEL][element_builder_constants.IMAGE_SRC_VAR_LABEL]

    # Extract mobile image variables
    mobile_image_var = html_attribute_var_mapping[element_builder_constants.MOBILE_LABEL][element_builder_constants.IMAGE_SRC_VAR_LABEL]

    # We use '' since these are device agnostic properties.
    lazy_loading_var = html_attribute_var_mapping[element_builder_constants.EMPTY_LABEL][element_builder_constants.IMAGE_LAZY_LOADING_VAR_LABEL]
    fetchpriority_var = html_attribute_var_mapping[element_builder_constants.EMPTY_LABEL][element_builder_constants.IMAGE_FETCH_PRIORTY_VAR_LABEL]

    # Ada compliance related variables.
    alt_text_var = html_attribute_var_mapping[element_builder_constants.EMPTY_LABEL][element_builder_constants.IMAGE_ALT_TEXT_VAR_LABEL]

    # Concatenate class names
    concat_class_name = " ".join(class_names)

    # Generate and return the responsive image HTML
    return generate_image_block(
        web_img_var = desktop_image_var,
        mob_img_var = mobile_image_var,
        img_class = concat_class_name,
        lazy_loading_var = lazy_loading_var,
        fetchpriority_var = fetchpriority_var,
        alt_text_var = alt_text_var,
        element_id = element_code_generation_config.element_id,
        block_type = element_code_generation_config.block_type,
        asset_mapper = asset_mapper
    )