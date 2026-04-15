from template_json_builder.code_generator.html_element_builder import element_builder_utils
from template_json_builder.code_generator.html_element_builder import element_builder_constants
from template_json_builder.models.schema_and_code.generation import liquid_code_generation
from pathlib import Path


def generate_text_div(
    text_var: str,
    text_class: str,
    element_id: str,
    block_type: str,
    heading_level_var: str,
    asset_mapper=None
) -> liquid_code_generation.ElementLevelLiquidCode:
    base_dir = Path(__file__).resolve().parent

    # Try to get snippet content from asset mapper first, then fallback to file system
    snippet_content = None
    snippet_filename = "main_text.liquid"
    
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
        "{%- render 'main_text',\n"
        "   text: " + text_var + ",\n"
        "   text_class: '" + text_class + "',\n"
        "   heading_level: " + heading_level_var + ",\n"
        "   element_id: '" + element_id + "',\n"
        "   block_type: " + block_type_liquid + ",\n"
        "   block_index: " + block_index_liquid + "\n"
        "-%}"
    )


    return liquid_code_generation.ElementLevelLiquidCode(
        liquid_code=liquid_code,
        snippets={"main_text": snippet_content},
        js_assets={}
    )


def create_element(element_code_generation_config, class_names, asset_mapper=None):
    """
    Generates the HTML for a text element based on the element code generation config and class names.

    Parameters:
        element_code_generation_config (object): Configuration object containing content property variables.
        class_names (list): List of CSS class names to apply to the text div.

    Returns:
        str: The generated HTML string for the text element.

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
    html_attribute_var_mapping = element_builder_utils.get_html_attribute_variables(
        element_code_generation_config
    )

    # Extract the text content variable
    text_content_var = content_property_var_mapping[element_builder_constants.TEXT_CONTENT_VAR_LABEL]

    # Ada compliance related variables.
    heading_level_var = html_attribute_var_mapping.get(
        element_builder_constants.TEXT_HEADING_LEVEL_VAR_LABEL
    )
    if not heading_level_var:
        raise KeyError(f"Heading level var '{element_builder_constants.TEXT_HEADING_LEVEL_VAR_LABEL}' not found.")

    # Concatenate class names
    concat_class_name = " ".join(class_names)

    # Generate and return the text div HTML
    return generate_text_div(
        text_content_var, 
        concat_class_name,
        element_id = element_code_generation_config.element_id,
        block_type = element_code_generation_config.block_type,
        heading_level_var = heading_level_var,
        asset_mapper = asset_mapper
    )