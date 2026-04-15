from template_json_builder.code_generator.html_element_builder import element_builder_utils
from template_json_builder.code_generator.html_element_builder import element_builder_constants
from template_json_builder.models.schema_and_code.generation import liquid_code_generation
from pathlib import Path


def generate_button_html(
    button_text_var: str, 
    button_link_var: str, 
    button_class: str,
    element_id: str,
    block_type: str,
    button_aria_label_var: str,
    asset_mapper=None
) -> liquid_code_generation.ElementLevelLiquidCode:
    
    base_dir = Path(__file__).resolve().parent

    # Try to get snippet content from asset mapper first, then fallback to file system
    snippet_content = None
    snippet_filename = "main_button.liquid"
    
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

    # Build the liquid render call
    liquid_code = (
        "{%- render 'main_button',\n"
        "   text: " + button_text_var + ",\n"
        "   link: " + button_link_var + ",\n"
        "   class: '" + button_class + "',\n"
        "   aria_label: " + button_aria_label_var + ",\n"
        "   element_id: '" + element_id + "',\n"
        "   block_type: " + block_type_liquid + ",\n"
        "   block_index: " + block_index_liquid + "\n"
        "-%}"
    )

    return liquid_code_generation.ElementLevelLiquidCode(
        liquid_code=liquid_code,
        snippets={"main_button": snippet_content},
        js_assets={}
    )


def create_element(element_code_generation_config, class_names, asset_mapper=None):
    """
    Generates the HTML for a button element based on the element code generation config and class names.

    Parameters:
        element_code_generation_config (object): Configuration object containing content property variables.
        class_names (list): List of CSS class names to be applied to the button.
        asset_mapper (AssetMapper): Asset mapper for loading snippets from database or file system.

    Returns:
        str: The generated HTML string for the button element.

    Raises:
        KeyError: If the required content property variable is not found in the mapping.
        ValueError: If the class_names list is empty.
    """
    # Validate class_names
    if not class_names:
        raise ValueError("Class names list cannot be empty.")

    # Get content property variable mapping
    content_property_var_mapping = element_builder_utils.get_content_property_variables(
        element_code_generation_config
    )
    
    html_attribute_var_mapping = element_builder_utils.get_html_attribute_variables(element_code_generation_config)

    # Fetch the button text variable
    button_text_var = content_property_var_mapping.get(
        element_builder_constants.BUTTON_TEXT_CONTENT_VAR_LABEL
    )
    if not button_text_var:
        raise KeyError(f"Button text variable '{element_builder_constants.BUTTON_TEXT_CONTENT_VAR_LABEL}' not found.")

    button_link_var = html_attribute_var_mapping.get(
        element_builder_constants.BUTTON_LINK_VAR_LABEL
    )
    if not button_link_var:
        raise KeyError(f"Button link var '{element_builder_constants.BUTTON_LINK_VAR_LABEL}' not found.")

    # Ada compliance related variables.
    button_aria_label_var = html_attribute_var_mapping.get(
        element_builder_constants.BUTTON_ARIA_LABEL_VAR_LABEL
    )
    if not button_aria_label_var:
        raise KeyError(f"Button aria label var '{element_builder_constants.BUTTON_ARIA_LABEL_VAR_LABEL}' not found.")


    # Concatenate class names into a single string
    concat_class_name = " ".join(class_names)

    # Generate and return the button HTML
    return generate_button_html(
        button_text_var, 
        button_link_var, 
        concat_class_name,
        element_id = element_code_generation_config.element_id,
        block_type = element_code_generation_config.block_type,
        button_aria_label_var = button_aria_label_var,
        asset_mapper = asset_mapper
    )