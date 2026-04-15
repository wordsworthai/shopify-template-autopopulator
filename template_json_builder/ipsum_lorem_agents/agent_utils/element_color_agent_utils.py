from typing import Dict, Any
import random
from template_json_builder.models.schema_and_code import element_level_properties
from template_json_builder.utils.section_metadata_providers.get_providers import get_providers_from_data_deps
from template_json_builder.autopopulation.autopopulators.graph_state import AutopopulationImmutableState
from template_json_builder.autopopulation import agent_output_utils

from template_json_builder.autopopulation.autopopulators.utils.brand_palette_utils import get_brand_palette_provider_for_section

from template_json_builder.models.autopop_dataclasses.prompt_spec.prompt_dataclasses import (
    BackgroundConditionedColorAutopopSectionInformationEntry,
    BackgroundConditionedButtonColorAutopopSectionInputModel,
    BackgroundConditionedMiscElementAutopopSectionInputModel,
    BackgroundConditionedTextColorAutopopSectionInputModel
)
from template_json_builder.models.autopop_dataclasses.prompt_spec.prompt_dataclasses import ModuleElement
import logging
logger = logging.getLogger(__name__)

def build_element_color_agent_input(
    imm: AutopopulationImmutableState,
    module_name: element_level_properties.AutopopulationModuleTypes,
    agents_output: Dict[str, Any],
    allow_random_color = False
) -> BackgroundConditionedTextColorAutopopSectionInputModel | BackgroundConditionedButtonColorAutopopSectionInputModel | BackgroundConditionedMiscElementAutopopSectionInputModel:
    allowed_module_names = [
        element_level_properties.AutopopulationModuleTypes.ELEMENT_BUTTON_COLOR.value,
        element_level_properties.AutopopulationModuleTypes.ELEMENT_TEXT_COLOR.value,
        element_level_properties.AutopopulationModuleTypes.ELEMENT_MISC_COLOR.value,
        element_level_properties.AutopopulationModuleTypes.ELEMENT_INPUT_COLOR.value,
    ]
    assert module_name in allowed_module_names, f"Module name {module_name} is not allowed"

    module_agent_context = imm.agents_context.template_context.template_module_level_context[module_name]
    assert module_agent_context.module_name == module_name
    
    # From agents output, get background color assigned in previous agent stage.
    grouped_background_colors = agent_output_utils.group_background_container_color(
        agents_output[element_level_properties.AutopopulationModuleTypes.CONTAINER_COLOR.value]
    )

    unique_section_element_parents = set()
    text_background_containers = []

    # Store all elements for this module inside the section.
    section_level_module_elements = {}
    for section_module_context in module_agent_context.sections:
        assert section_module_context.module_name == module_name

        if section_module_context.section_id not in section_level_module_elements:
            section_level_module_elements[section_module_context.section_id] = []
        
        for element_module_context in section_module_context.element_module_level_context:
            element_id = element_module_context.element_id
            element_block_type = element_module_context.block_type if element_module_context.block_type else 'wwai_base_settings'
            assert element_module_context.module_name == module_name
            element_type = element_module_context.element_type

            if element_module_context.block_type is not None:
                block_size = element_module_context.element_agent_context.block_size
                if block_size > 0:
                    # There might be case at module level, where the block size might be -1
                    # This happens because while element might be defined inside a block, the property corresponding to 
                    # the module might be defined at section level. For example border color of a tag container    
                    for index in range(block_size):
                        section_level_module_elements[section_module_context.section_id].append(
                            ModuleElement(
                                element_id=element_id,
                                block_type=element_block_type,
                                block_index=index,
                                element_type=element_type,
                                parent_element_id=element_module_context.element_agent_context.parent_element_id,
                                parent_element_block_type=element_module_context.element_agent_context.parent_element_block_type
                            )
                        )
                else:
                    section_level_module_elements[section_module_context.section_id].append(
                        ModuleElement(
                            element_id=element_id,
                            block_type=element_block_type,
                            block_index=-1,
                            element_type=element_type,
                            parent_element_id=element_module_context.element_agent_context.parent_element_id,
                            parent_element_block_type=element_module_context.element_agent_context.parent_element_block_type
                        )
                    )
            else:
                section_level_module_elements[section_module_context.section_id].append(
                    ModuleElement(
                        element_id=element_id,
                        block_type="wwai_base_settings",
                        block_index=-1,
                        element_type=element_type,
                        parent_element_id=element_module_context.element_agent_context.parent_element_id,
                        parent_element_block_type=element_module_context.element_agent_context.parent_element_block_type
                    )
                )

            if module_name == element_level_properties.AutopopulationModuleTypes.ELEMENT_TEXT_COLOR.value:
                # Allow checkbox (label is text) and link (same FontColorRole logic as text).
                assert element_type in [
                    element_level_properties.ElementType.TEXT.value,
                    element_level_properties.ElementType.CHECKBOX.value,
                    element_level_properties.ElementType.LINK.value,
                ]
            elif module_name == element_level_properties.AutopopulationModuleTypes.ELEMENT_BUTTON_COLOR.value:
                assert element_type == element_level_properties.ElementType.BUTTON.value
            elif module_name == element_level_properties.AutopopulationModuleTypes.ELEMENT_MISC_COLOR.value:
                assert element_type not in [element_level_properties.ElementType.TEXT.value, element_level_properties.ElementType.BUTTON.value]
            elif module_name == element_level_properties.AutopopulationModuleTypes.ELEMENT_INPUT_COLOR.value:
                assert element_type in [
                    element_level_properties.ElementType.INPUT.value,
                    element_level_properties.ElementType.CHECKBOX.value,
                    element_level_properties.ElementType.DROPDOWN.value,
                ]
            
            key = (
                section_module_context.section_id, 
                element_module_context.element_agent_context.parent_element_id, 
                element_module_context.element_agent_context.parent_element_block_type
            )
            if key in unique_section_element_parents:
                # this parent already exists in the list, so we don't need to add it again
                continue
            
            background_container_color_hex = None
            if allow_random_color:
                if key in grouped_background_colors:
                    background_container_color_hex = grouped_background_colors[key]
                else:
                    # Pick a random color from the grouped background colors.
                    logger.info("Picking a random color from the grouped background colors.")
                    background_container_color_hex = random.choice(list(grouped_background_colors.values()))
            else:
                assert key in grouped_background_colors
                background_container_color_hex = grouped_background_colors[key]

            # Add to the list, so we dont create an entry again for this parent.
            unique_section_element_parents.add(key)
            text_background_containers.append(
                BackgroundConditionedColorAutopopSectionInformationEntry(
                    section_index=section_module_context.section_agent_context.section_index,
                    background_container_element_id=element_module_context.element_agent_context.parent_element_id,
                    background_container_block_type=element_module_context.element_agent_context.parent_element_block_type,
                    background_container_color_hex=background_container_color_hex,
                )
            )

    providers = get_providers_from_data_deps(imm.data_dependencies)
    primary_brand_provider = get_brand_palette_provider_for_section(providers)
    
    if module_name == element_level_properties.AutopopulationModuleTypes.ELEMENT_TEXT_COLOR.value:
        text_color_palette = primary_brand_provider.get_text_color_palette()
        # Convert to dictionary if needed for Pydantic validation
        if hasattr(text_color_palette, 'model_dump'):
            text_color_data = text_color_palette.model_dump()
        else:
            text_color_data = text_color_palette
        agent_input = BackgroundConditionedTextColorAutopopSectionInputModel(
            possible_text_colors=text_color_data,
            text_background_containers=text_background_containers,
            section_elements=section_level_module_elements
        )
    elif module_name == element_level_properties.AutopopulationModuleTypes.ELEMENT_BUTTON_COLOR.value:
        button_color_palette = primary_brand_provider.get_button_color_palette()
        # Convert to dictionary if needed for Pydantic validation
        if hasattr(button_color_palette, 'model_dump'):
            button_color_data = button_color_palette.model_dump()
        else:
            button_color_data = button_color_palette
        agent_input = BackgroundConditionedButtonColorAutopopSectionInputModel(
            possible_button_colors=button_color_data,
            button_background_containers=text_background_containers,
            section_elements=section_level_module_elements
        )
    elif module_name == element_level_properties.AutopopulationModuleTypes.ELEMENT_MISC_COLOR.value:
        misc_color_palette = primary_brand_provider.get_aux_color_palette()
        # Convert to dictionary if needed for Pydantic validation
        if hasattr(misc_color_palette, 'model_dump'):
            misc_color_data = misc_color_palette.model_dump()
        else:
            misc_color_data = misc_color_palette
        agent_input = BackgroundConditionedMiscElementAutopopSectionInputModel(
            misc_color_sheet=misc_color_data,
            misc_element_background_containers=text_background_containers,
            section_elements=section_level_module_elements
        )
    elif module_name == element_level_properties.AutopopulationModuleTypes.ELEMENT_INPUT_COLOR.value:
        text_color_palette = primary_brand_provider.get_text_color_palette()
        if hasattr(text_color_palette, 'model_dump'):
            text_color_data = text_color_palette.model_dump()
        else:
            text_color_data = text_color_palette
        agent_input = BackgroundConditionedTextColorAutopopSectionInputModel(
            possible_text_colors=text_color_data,
            text_background_containers=text_background_containers,
            section_elements=section_level_module_elements
        )
    else:
        raise ValueError(f"Module name {module_name} is not allowed")

    return agent_input