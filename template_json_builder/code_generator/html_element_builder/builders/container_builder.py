from template_json_builder.code_generator.html_element_builder import element_builder_utils
from template_json_builder.code_generator.html_element_builder import element_builder_constants
from template_json_builder.models.schema_and_code import ElementLevelLiquidCode


def _generate_html(
    container_class,
    element_id,
    block_type
):
    """
    Generates the HTML string with dynamic values for class name and data attributes.

    Parameters:
        container_class (str): The class name for the outer container.
        element_id (str): Unique element ID for tracking.
        block_type (str or None): Block type, or None for section settings.

    Returns:
        ElementLevelLiquidCode: The generated liquid code.
    """
    if block_type is not None:
        block_type_attr = 'data-wwai-block-type="' + block_type + '"'
        block_index_attr = 'data-wwai-block-index={{ forloop.index0 }}'
    else:
        block_type_attr = 'data-wwai-block-type="wwai_base_settings"'
        block_index_attr = 'data-wwai-block-index="-1"'

    liquid_code = (
        '<div class="' + container_class + '"\n'
        '  data-wwai-element-id="' + element_id + '"\n'
        '  ' + block_type_attr + '\n'
        '  ' + block_index_attr + '>\n'
        '</div>'
    )

    return ElementLevelLiquidCode(
        liquid_code=liquid_code,
        snippets={}
    )


def create_element(element_code_generation_config, class_names, asset_mapper=None):
    """
    Generates the HTML for a container element based on the element code generation config and class names.

    Parameters:
        element_code_generation_config (object): Configuration object containing content property variables.
        class_names (list): List of CSS class names to be applied to the container.
        asset_mapper (dict): Asset mapper to use for asset URLs.
    Returns:
        str: The generated HTML string for the container element.

    Raises:
        ValueError: If the class_names list is empty.
    """
    # Validate class_names
    if not class_names:
        raise ValueError("Class names list cannot be empty.")

    # Concatenate class names into a single string
    concat_class_name = " ".join(class_names)

    # Generate and return the container HTML
    return _generate_html(
        concat_class_name, 
        element_id = element_code_generation_config.element_id,
        block_type = element_code_generation_config.block_type
    )
