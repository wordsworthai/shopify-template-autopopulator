from template_json_builder.code_generator.html_element_builder import element_builder_utils
from template_json_builder.code_generator.html_element_builder import element_builder_constants
from template_json_builder.models.schema_and_code import ElementLevelLiquidCode

def create_element(element_code_generation_config, class_names, asset_mapper=None):
    """
    Default builder that returns a generic HTML structure.

    Parameters:
        element_code_generation_config: 
        class_names (list): The CSS classes to add to the element.
        asset_mapper (dict): Asset mapper to use for asset URLs.
    Returns:
        str: A default HTML structure with the specified class names.
    """
    html_code_label = element_code_generation_config.html_code_label
    class_attribute = " ".join(class_names) if class_names else "default-class"
    label_content = html_code_label if html_code_label else ""
    
    element_id = element_code_generation_config.element_id
    block_type = element_code_generation_config.block_type
    if block_type:
        block_type_attr = 'data-wwai-block-type="' + block_type + '"'
        block_index_attr = 'data-wwai-block-index={{ forloop.index0 }}'
    else:
        block_type_attr = 'data-wwai-block-type="wwai_base_settings"'
        block_index_attr = 'data-wwai-block-index="-1"'

    # Construct liquid code
    liquid_code = (
        '<div class="' + class_attribute + '"\n'
        '  data-wwai-element-id="' + element_id + '"\n'
        '  ' + block_type_attr + '\n'
        '  ' + block_index_attr + '>\n'
        '  ' + label_content + '\n'
        '</div>'
    )
    return ElementLevelLiquidCode(
        liquid_code=liquid_code,
        snippets={},  # No snippets used here
        js_assets = {} # No js assets used here
    )
