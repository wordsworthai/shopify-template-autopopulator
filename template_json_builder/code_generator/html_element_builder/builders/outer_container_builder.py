from template_json_builder.code_generator.html_element_builder import element_builder_utils
from template_json_builder.code_generator.html_element_builder import element_builder_constants
from template_json_builder.models.schema_and_code.generation import liquid_code_generation


def _generate_html(
    full_layout_var: str,
    outer_container_class: str
) -> liquid_code_generation.ElementLevelLiquidCode:
    """
    Returns ElementLevelLiquidCode for a container block with conditional full-width layout.

    Args:
        full_layout_var (str): The Liquid variable for section.settings.full_layout.
        outer_container_class (str): The outer wrapper class.

    Returns:
        ElementLevelLiquidCode: Contains inline HTML Liquid code and no snippets or JS.
    """
    template = """
    <div class="###_outer_container_class_### {% if ###_full_layout_### %} wwai-w-full{% else %} wwai-page-width{% endif %} wwai-mx-auto">
    </div>
    """
    liquid_code = template.replace("###_outer_container_class_###", outer_container_class)
    liquid_code = liquid_code.replace("###_full_layout_###", full_layout_var)

    return liquid_code_generation.ElementLevelLiquidCode(
        liquid_code=liquid_code,
        snippets={},  # No snippets used here
        js_assets={}  # No JS assets for container logic
    )


def create_element(element_code_generation_config, class_names, asset_mapper=None):
    """
    Generates the HTML for an outer container element based on the element code generation config and class names.

    Parameters:
        element_code_generation_config (object): Configuration object containing layout property variables.
        class_names (list): List of CSS class names to apply to the outer container.
        asset_mapper (dict): Asset mapper to use for asset URLs.
    Returns:
        str: The generated HTML string for the outer container element.

    Raises:
        KeyError: If required variables are missing in the configuration.
        ValueError: If class_names is empty.
    """
    # Validate class_names
    if not class_names:
        raise ValueError("Class names list cannot be empty.")

    # Fetch layout property variables
    layout_property_var_mapping = element_builder_utils.get_layout_property_variables(
        element_code_generation_config
    )

    # Extract the full layout variable
    full_layout_var = layout_property_var_mapping[element_builder_constants.OUTER_CONTAINER_FULL_WIDTH_LAYOUT_VAR_LABEL]

    # Concatenate class names
    concat_class_name = " ".join(class_names)

    # Generate and return the HTML
    return _generate_html(
        full_layout_var, 
        concat_class_name
    )