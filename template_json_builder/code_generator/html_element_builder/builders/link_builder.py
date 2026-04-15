from template_json_builder.code_generator.html_element_builder import element_builder_utils
from template_json_builder.code_generator.html_element_builder import element_builder_constants
from template_json_builder.models.schema_and_code.generation import liquid_code_generation
from pathlib import Path

def generate_link_html(
    link_href_var, 
    link_text_var, 
    link_underline_var,
    link_class,
    element_id,
    block_type,
    link_aria_label_var,
    asset_mapper=None
):
    """
    Generates Liquid code for rendering a link with dynamic href, text content, and class name.

    Args:
        link_href_var: Liquid variable for the link href
        link_text_var: Liquid variable for the link text content
        link_class: CSS class string to apply to the link
        snippet_name: Name of the snippet file (default: main_link)

    Returns:
        An ElementLevelLiquidCode object containing the render call and snippet.
    """
    base_dir = Path(__file__).resolve().parent

    # Try to get snippet content from asset mapper first, then fallback to file system
    snippet_content = None
    snippet_filename = "main_link.liquid"
    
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
        "{%- render 'main_link',\n"
        "   text: " + link_text_var + ",\n"
        "   url: " + link_href_var + ",\n"
        "   underline: " + link_underline_var + ",\n"
        "   link_class: '" + link_class + "',\n"
        "   aria_label: " + link_aria_label_var + ",\n"
        "   element_id: '" + element_id + "',\n"
        "   block_type: " + block_type_liquid + ",\n"
        "   block_index: " + block_index_liquid + "\n"
        "-%}"
    )

    return liquid_code_generation.ElementLevelLiquidCode(
        liquid_code=liquid_code,
        snippets={"main_link": snippet_content},
        js_assets={}
    )


def create_element(element_code_generation_config, class_names, asset_mapper=None):
    """
    Generates the HTML for a link element based on the element code generation config and class names.

    Parameters:
        element_code_generation_config (object): Configuration object containing content and attribute property variables.
        class_names (list): List of CSS class names to apply to the link.

    Returns:
        liquid_code_generation.ElementLevelLiquidCode: The generated link element structure.

    Raises:
        KeyError: If required variables are missing in the configuration.
        ValueError: If class_names is empty.
    """
    # Validate class_names
    if not class_names:
        raise ValueError("Class names list cannot be empty.")

    # Fetch content and HTML attribute variables
    content_property_var_mapping = element_builder_utils.get_content_property_variables(
        element_code_generation_config
    )
    html_attribute_var_mapping = element_builder_utils.get_html_attribute_variables(
        element_code_generation_config
    )

    # Extract link variables
    link_href_var = html_attribute_var_mapping[element_builder_constants.LINK_HREF_VAR_LABEL]
    link_underline_var = html_attribute_var_mapping[element_builder_constants.LINK_UNDERLINE_VAR_LABEL]
    link_text_var = content_property_var_mapping[element_builder_constants.LINK_TEXT_CONTENT_VAR_LABEL]

    
    # Ada compliance related variables.
    link_aria_label_var = html_attribute_var_mapping.get(
        element_builder_constants.LINK_ARIA_LABEL_VAR_LABEL
    )
    if not link_aria_label_var:
        raise KeyError(f"Link aria label var '{element_builder_constants.LINK_ARIA_LABEL_VAR_LABEL}' not found.")

    # Concatenate class names
    concat_class_name = " ".join(class_names)

    # Generate and return the link HTML
    return generate_link_html(
        link_href_var, 
        link_text_var,
        link_underline_var,
        concat_class_name,
        element_id = element_code_generation_config.element_id,
        block_type = element_code_generation_config.block_type,
        link_aria_label_var = link_aria_label_var,
        asset_mapper = asset_mapper
    )