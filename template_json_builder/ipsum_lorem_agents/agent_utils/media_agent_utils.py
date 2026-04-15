from typing import Dict, Any
from template_json_builder.models.schema_and_code import element_level_properties
from template_json_builder.models.autopop_dataclasses.prompt_spec.prompt_dataclasses_media import (
    SectionImageElementAutopopInputModel,
    SectionMediaElementAutopopInputEntry,
    SectionVideoElementAutopopInputModel,
)
from template_json_builder.autopopulation.autopopulators.graph_state import AutopopulationImmutableState

def section_specific_content_media_module(
    imm: AutopopulationImmutableState, 
    section_id: str, 
    data_context: Dict[str, Any],
    module_name: str,
    brand_url: str,
    entity_url: str
):
    assert module_name in [
        element_level_properties.AutopopulationModuleTypes.CONTENT_IMAGE.value, 
        element_level_properties.AutopopulationModuleTypes.CONTENT_VIDEO.value
    ]
    section_module_level_context = imm.agents_context.sections[section_id].section_module_level_context[module_name]
    section_agent_context = section_module_level_context.section_agent_context
    
    element_info = []
    for element_module_context in section_module_level_context.element_module_level_context:
        assert element_module_context.module_name == module_name, (element_module_context.module_name, module_name)
        element_id = element_module_context.element_id
        element_block_type = element_module_context.block_type if element_module_context.block_type else 'wwai_base_settings'
        element_type = element_module_context.element_type
        
        if module_name == element_level_properties.AutopopulationModuleTypes.CONTENT_IMAGE.value:
            assert element_type == element_level_properties.ElementType.IMAGE.value
        else:
            assert element_type == element_level_properties.ElementType.VIDEO.value
        
        # In these cases, mostly element was defined, but its optional and maybe it 
        # image or video, where one is not set.
        if element_module_context.element_agent_context.media_metadata is None:
            continue
            
        section_media_provider_list_str = []
        if element_module_context.block_type is not None:
            block_size = element_module_context.element_agent_context.block_size
            for index in range(block_size):
                element_info.append(
                    SectionMediaElementAutopopInputEntry(
                        section_index=section_agent_context.section_index, 
                        section_l0=section_agent_context.section_l0, 
                        section_l1=section_agent_context.section_l1,
                        media_provider_list=section_media_provider_list_str,
                        element_id=element_id, 
                        block_type=element_block_type, 
                        block_index=index,
                        media_metadata=element_module_context.element_agent_context.media_metadata
                    )
                )
        else:
            element_info.append(
                SectionMediaElementAutopopInputEntry(
                    section_index=section_agent_context.section_index, 
                    section_l0=section_agent_context.section_l0, 
                    section_l1=section_agent_context.section_l1,
                    media_provider_list=section_media_provider_list_str,
                    element_id=element_id, 
                    block_type="wwai_base_settings", 
                    block_index=-1,
                    media_metadata=element_module_context.element_agent_context.media_metadata
                )
            )
    if module_name == element_level_properties.AutopopulationModuleTypes.CONTENT_IMAGE.value:
        return SectionImageElementAutopopInputModel(
            brand_url=brand_url,
            entity_url=entity_url,
            images=element_info,
            data_context=data_context
        )
    else:
        return SectionVideoElementAutopopInputModel(
            brand_url=brand_url,
            entity_url=entity_url,
            videos=element_info,
            data_context=data_context
        )