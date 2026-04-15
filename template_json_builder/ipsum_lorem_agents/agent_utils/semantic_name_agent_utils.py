from template_json_builder.models.schema_and_code import element_level_properties
from template_json_builder.models.autopop_dataclasses.prompt_spec.prompt_dataclasses import SectionElementSemanticNameInferenceInputModel, SectionElementSemanticNameInferenceInfo, SemanticNameMappingEntry
from template_json_builder.utils.section_metadata_providers.get_providers import get_providers_from_data_deps
from template_json_builder.autopopulation.autopopulators.graph_state import AutopopulationImmutableState


def get_text_semantic_name_mapping_description(imm: AutopopulationImmutableState) -> list:
    providers = get_providers_from_data_deps(imm.data_dependencies)
    semantic_name_description_providers = providers["semantic_name_description"]
    assert semantic_name_description_providers.is_initialized_successfully()
    semantic_name_mapping_entries = []
    for semantic_name in semantic_name_description_providers.get_all_available_names_by_type("text"):
        description = semantic_name_description_providers.get_text_semantic_name_description(
            semantic_name
        )
        semantic_name_mapping_entries.append(
            SemanticNameMappingEntry(
                semantic_name=semantic_name, 
                description=description
            )
        )
    return semantic_name_mapping_entries


def build_semantic_name_agent_input(imm: AutopopulationImmutableState) -> SectionElementSemanticNameInferenceInputModel:
    module_name = element_level_properties.AutopopulationModuleTypes.SEMANTIC_NAME.value
    module_agent_context = imm.agents_context.template_context.template_module_level_context[module_name]
    assert module_agent_context.module_name == module_name
    section_entries = []
    for section_module_context in module_agent_context.sections:
        assert section_module_context.module_name == module_name, section_module_context.module_name
        for element_module_context in section_module_context.element_module_level_context:
            assert element_module_context.module_name == module_name, (element_module_context.module_name, module_name)
            element_id = element_module_context.element_id
            element_block_type = element_module_context.block_type if element_module_context.block_type else 'wwai_base_settings'
            element_type = element_module_context.element_type
            
            assert element_type in [
                element_level_properties.ElementType.TEXT.value,
                element_level_properties.ElementType.BUTTON.value,
                element_level_properties.ElementType.LINK.value,
                element_level_properties.ElementType.INPUT.value,
                element_level_properties.ElementType.CHECKBOX.value,
                element_level_properties.ElementType.DROPDOWN.value,
            ]

            # Semantic name will be processed and created from output of element color prompt.
            if element_type == element_level_properties.ElementType.BUTTON.value:
                continue
            
            # We will try to populate semantic name for the following element types:
            # - TEXT
            # - LINK
            # - INPUT
            # - CHECKBOX
            # - DROPDOWN
            # We will use the text semantics only to populate other semantic names.
            assert element_type in [
                element_level_properties.ElementType.TEXT.value,
                element_level_properties.ElementType.LINK.value,
                element_level_properties.ElementType.INPUT.value,
                element_level_properties.ElementType.CHECKBOX.value,
                element_level_properties.ElementType.DROPDOWN.value
            ]
            

            section_element_info = SectionElementSemanticNameInferenceInfo(
                section_id=section_module_context.section_id, 
                section_index=section_module_context.section_agent_context.section_index, 
                section_l0=section_module_context.section_agent_context.section_l0, 
                section_l1=section_module_context.section_agent_context.section_l1, 
                reference_font_size=element_module_context.element_agent_context.reference_font_size, 
                element_id=element_id, 
                block_type=element_block_type
            )
            section_entries.append(section_element_info)

    
    agent_input = SectionElementSemanticNameInferenceInputModel(
        section_info=section_entries,
        semantic_mapping=get_text_semantic_name_mapping_description(imm),
    )
    return agent_input