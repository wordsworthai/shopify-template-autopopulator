from template_json_builder.models.schema_and_code import element_level_properties
from template_json_builder.autopopulation.autopopulators.graph_state import AutopopulationImmutableState

from template_json_builder.models.autopop_dataclasses.prompt_spec.prompt_dataclasses import (
    ContentAgentInputModel,
    ContentAgentSectionInformationEntry,
    ContentAgentElementInfoEntry,
    ContentAgentHtmlInputModel,
    ContentAgentHtmlElementEntry,
)

def section_specific_content_text_module(imm: AutopopulationImmutableState, section_id: str, data_context: str):
    module_name = element_level_properties.AutopopulationModuleTypes.CONTENT_TEXT.value
    section_module_level_context = imm.agents_context.sections[section_id].section_module_level_context[module_name]
    section_agent_context = section_module_level_context.section_agent_context
    
    element_info = []
    for element_module_context in section_module_level_context.element_module_level_context:
        assert element_module_context.module_name == module_name, (element_module_context.module_name, module_name)
        element_id = element_module_context.element_id
        element_block_type = element_module_context.block_type if element_module_context.block_type else 'wwai_base_settings'
        element_type = element_module_context.element_type
        max_word_count = element_module_context.element_agent_context.max_word_count
        max_word_count = max_word_count if max_word_count is not None else 0
        assert element_type in [
            element_level_properties.ElementType.TEXT.value,
            element_level_properties.ElementType.BUTTON.value,
            element_level_properties.ElementType.LINK.value,
        ]
        if element_module_context.block_type is not None:
            block_size = element_module_context.element_agent_context.block_size
            for index in range(block_size):
                element_info.append(
                    ContentAgentElementInfoEntry(
                        element_id=element_id,  
                        block_type=element_block_type,
                        block_index=index, 
                        max_word_count=max_word_count
                    )
                )
        else:
            element_info.append(
                ContentAgentElementInfoEntry(
                    element_id=element_id,  
                    block_type="wwai_base_settings",
                    block_index="-1", 
                    max_word_count=max_word_count
                )
            )
    
    section_info=ContentAgentSectionInformationEntry(
        section_index=section_agent_context.section_index,
        section_id=section_id,
        section_l0=section_agent_context.section_l0,
        section_l1=section_agent_context.section_l1
    )
    section_content_description = section_agent_context.section_content_description

    agent_input = ContentAgentInputModel(
        section_info=section_info,
        section_content_description=section_content_description,
        data_context=data_context,
        element_info=element_info
    )
    return agent_input


def section_specific_content_html_module(
    imm: AutopopulationImmutableState, section_id: str
) -> ContentAgentHtmlInputModel:
    """Build agent input for HTML content (maps, embeds) for a single section."""
    module_name = element_level_properties.AutopopulationModuleTypes.CONTENT_HTML.value
    section_context = imm.agents_context.sections.get(section_id)
    if not section_context or module_name not in section_context.section_module_level_context:
        return ContentAgentHtmlInputModel(
            section_info=ContentAgentSectionInformationEntry(
                section_index=-1, section_id=section_id, section_l0="", section_l1=""
            ),
            element_info=[],
        )

    section_module_level_context = section_context.section_module_level_context[module_name]
    section_agent_context = section_module_level_context.section_agent_context

    element_info = []
    for element_module_context in section_module_level_context.element_module_level_context:
        if element_module_context.module_name != module_name:
            continue
        if element_module_context.element_type != element_level_properties.ElementType.HTML.value:
            continue

        element_id = element_module_context.element_id
        element_block_type = (
            element_module_context.block_type
            if element_module_context.block_type
            else "wwai_base_settings"
        )

        if element_module_context.block_type is not None:
            block_size = element_module_context.element_agent_context.block_size
            for index in range(block_size):
                element_info.append(
                    ContentAgentHtmlElementEntry(
                        element_id=element_id,
                        block_type=element_block_type,
                        block_index=index,
                    )
                )
        else:
            element_info.append(
                ContentAgentHtmlElementEntry(
                    element_id=element_id,
                    block_type="wwai_base_settings",
                    block_index=-1,
                )
            )

    section_info = ContentAgentSectionInformationEntry(
        section_index=section_agent_context.section_index,
        section_id=section_id,
        section_l0=section_agent_context.section_l0,
        section_l1=section_agent_context.section_l1,
    )

    return ContentAgentHtmlInputModel(
        section_info=section_info,
        element_info=element_info,
    )