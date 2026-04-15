from template_json_builder.models.schema_and_code.element_level_properties import AutopopulationModuleTypes
from template_json_builder.models.autopop_dataclasses.prompt_spec.prompt_dataclasses import BackgroundColorAutopopSectionInformationEntry, BackgroundColorAutopopInputModel
from template_json_builder.utils.section_metadata_providers.get_providers import get_providers_from_data_deps
from template_json_builder.autopopulation.autopopulators.graph_state import AutopopulationImmutableState
from template_json_builder.autopopulation.autopopulators.utils.brand_palette_utils import get_brand_palette_provider_for_section


def build_container_color_agent_input(imm: AutopopulationImmutableState) -> BackgroundColorAutopopInputModel:
    module_name = AutopopulationModuleTypes.CONTAINER_COLOR.value
    module_agent_context = imm.agents_context.template_context.template_module_level_context[module_name]
    assert module_agent_context.module_name == module_name
    section_entries = []
    for section_module_context in module_agent_context.sections:
        assert section_module_context.module_name == module_name
        for element_module_context in section_module_context.element_module_level_context:
            assert element_module_context.module_name == module_name
            element_id = element_module_context.element_id
            element_block_type = element_module_context.block_type if element_module_context.block_type else 'wwai_base_settings'
            element_type = element_module_context.element_type
            entry = BackgroundColorAutopopSectionInformationEntry(
                section_id=section_module_context.section_id,
                section_index=section_module_context.section_agent_context.section_index,
                section_l0=section_module_context.section_agent_context.section_l0,
                section_l1=section_module_context.section_agent_context.section_l1,
                section_style_description=section_module_context.section_agent_context.section_style_description,
                element_id=element_id,
                block_type=element_block_type,
                parent_element_id=element_module_context.element_agent_context.parent_element_id,
                parent_element_block_type=element_module_context.element_agent_context.parent_element_block_type,
            )
            section_entries.append(entry)
    
    providers = get_providers_from_data_deps(imm.data_dependencies)
    
    primary_brand_provider = get_brand_palette_provider_for_section(providers)
    background_color_palette = primary_brand_provider.get_background_color_palette()
    
    # Convert to dictionary if needed for Pydantic validation
    if hasattr(background_color_palette, 'model_dump'):
        brand_palette_data = background_color_palette.model_dump()
    else:
        brand_palette_data = background_color_palette
    
    agent_input = BackgroundColorAutopopInputModel(
        brand_palette=brand_palette_data,
        section_information=section_entries,
    )
    return agent_input
