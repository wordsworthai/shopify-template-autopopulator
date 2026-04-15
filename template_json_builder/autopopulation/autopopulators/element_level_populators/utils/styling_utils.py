"""
Utils for styling module autopopulation.
"""
from template_json_builder.autopopulation.autopopulators.element_level_populators.utils import element_property_schema_generation_utils
from template_json_builder.models.autopop_dataclasses.pipeline_dataclasses import ElementModuleLevelContext
from typing import Optional, List
from template_json_builder.models.schema_and_code import element_level_properties
from template_json_builder.models.autopop_dataclasses.prompt_spec.brand_palette import ButtonVariant


def validate_styling_module_inputs(
    element_module_context: ElementModuleLevelContext
) -> None:
    """
    Validate that all required inputs are present for styling module autopopulation.
    
    Args:
        element_module_context: The element module context to validate
        
    Raises:
        AssertionError: If any required inputs are missing or invalid
    """
    assert element_module_context.element_codegen_config is not None, "Codegen config is required for styling module"
    assert element_module_context.element_properties is not None, "Element properties are required for styling module"
    
    element_type = element_module_context.element_type
    assert element_type in [
        element_level_properties.ElementType.TEXT.value, 
        element_level_properties.ElementType.BUTTON.value,
        element_level_properties.ElementType.LINK.value,
        element_level_properties.ElementType.INPUT.value,
        element_level_properties.ElementType.CHECKBOX.value,
        element_level_properties.ElementType.DROPDOWN.value
    ], "Element type must be text, link, input, checkbox, dropdown, or button for styling module"
    
    element_semantic_metadata = element_module_context.element_semantic_metadata
    element_semantic_name = element_semantic_metadata.get('semantic_name')
    assert element_semantic_name is not None, "Element semantic name is required for styling module"



def process_element_property_for_open_field_mapping(
    element_id: str, 
    block_type: Optional[str],
    should_css_be_defined_inside_block: bool,
    element_property_info: element_level_properties.ElementPropertyInfo
):
    """Process a single section detail and return grouped mapping."""        
    varies_across_blocks = element_property_info.shopify_schema_info.varies_across_blocks

    section_open_fields = []
    block_open_fields = []
    
    device_list = element_property_schema_generation_utils.get_device_list(
        element_property_info.styles_info.differ_across_devices
    )

    for device in device_list:
        open_field_name = element_property_schema_generation_utils.generate_open_field_id_for_element_property_for_device(
            element_id,
            element_property_info,
            device=device
        )

        open_field_created_inside_section_setting = False
        # Decide grouping key
        if block_type is not None:
            if not should_css_be_defined_inside_block and not varies_across_blocks:
                open_field_created_inside_section_setting = True
        else:
            # If block_type is None, then the open field is created inside the section setting.
            open_field_created_inside_section_setting = True


        if open_field_created_inside_section_setting:
            section_open_fields.append(open_field_name)
        else:
            block_open_fields.append(open_field_name)

    return section_open_fields, block_open_fields


def apply_element_properties_to_copy_settings(
    element_module_context: ElementModuleLevelContext,
    module_element_properties: List[element_level_properties.ElementPropertyInfo],
    resolved: dict,
    copy_settings
) -> None:
    """
    Apply resolved element properties to copy settings for both section and block level.
    
    Args:
        element_module_context: The element module context containing element information
        module_element_properties: List of element property information to process
        resolved: Dictionary of resolved property values
        copy_settings: The copy settings object to update
    """
    for element_property_info in module_element_properties:
        section_open_fields, block_open_fields = process_element_property_for_open_field_mapping(
            element_id=element_module_context.element_id,
            block_type=element_module_context.block_type,
            should_css_be_defined_inside_block=element_module_context.element_codegen_config.element_data.should_css_be_defined_inside_block,
            element_property_info=element_property_info
        )
        resolved_property_value = resolved.get(element_property_info.property_field_name)
        
        # Apply to section settings
        for section_open_field in section_open_fields:
            copy_settings.section_settings[section_open_field] = resolved_property_value
        
        # Apply to block settings
        for block_open_field in block_open_fields:
            for block_setting in copy_settings.template_block_settings:
                if block_setting.address.block_type == element_module_context.block_type:
                    block_setting.values[block_open_field] = resolved_property_value


def infer_semantic_name(element_id: str, element_type: str) -> str:
    """
    Infer the semantic name for the element context.
    """
    semantic_name = element_id
    if element_id.startswith("block__"):
        semantic_name = element_id.split("__")[1]
    
    if element_type == element_level_properties.ElementType.BUTTON.value:
        if semantic_name == 'add_to_cart':
            return ButtonVariant.ADD_TO_CART.value
        return semantic_name
    elif element_type in [
        element_level_properties.ElementType.TEXT.value, 
        element_level_properties.ElementType.LINK.value, 
        element_level_properties.ElementType.INPUT.value, 
        element_level_properties.ElementType.CHECKBOX.value, 
        element_level_properties.ElementType.DROPDOWN.value
    ]:
        # We use text semantic name convention for other element types.
        return semantic_name
    else:
        assert False, f"Element type {element_type} not supported"