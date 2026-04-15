from typing import Dict, Any
from template_json_builder.models.schema_and_code import element_level_properties
from template_json_builder.models.autopop_dataclasses.prompt_spec.prompt_dataclasses import (
    ProductAgentInputModel,
    ProductAgentSectionInformationEntry,
    ProductAgentElementInfoEntry,
)
from template_json_builder.autopopulation.autopopulators.graph_state import AutopopulationImmutableState


def section_specific_product_module(
    imm: AutopopulationImmutableState, 
    section_id: str, 
    data_context: Dict[str, Any]
):
    module_name = element_level_properties.AutopopulationModuleTypes.CONTENT_PRODUCT.value
    section_module_level_context = imm.agents_context.sections[section_id].section_module_level_context[module_name]
    section_agent_context = section_module_level_context.section_agent_context
    
    element_info = []
    for element_module_context in section_module_level_context.element_module_level_context:
        assert element_module_context.module_name == module_name, (element_module_context.module_name, module_name)
        element_id = element_module_context.element_id
        element_block_type = element_module_context.block_type if element_module_context.block_type else 'wwai_base_settings'
        element_type = element_module_context.element_type
        assert element_type in [
            element_level_properties.ElementType.PRODUCT.value,
        ]
        if element_block_type is not None:
            block_size = element_module_context.element_agent_context.block_size
            for index in range(block_size):
                element_info.append(
                    ProductAgentElementInfoEntry(
                        element_id=element_id,  
                        block_type=element_block_type,
                        block_index=index, 
                    )
                )
        else:
            element_info.append(
                ProductAgentElementInfoEntry(
                    element_id=element_id,  
                    block_type="wwai_base_settings",
                    block_index="-1", 
                )
            )
    
    section_info=ProductAgentSectionInformationEntry(
        section_index=section_agent_context.section_index,
        section_id=section_id,
        section_l0=section_agent_context.section_l0,
        section_l1=section_agent_context.section_l1
    )
    section_content_description = section_agent_context.section_content_description

    agent_input = ProductAgentInputModel(
        section_info=section_info,
        section_content_description=section_content_description,
        data_context=data_context,
        element_info=element_info
    )
    return agent_input