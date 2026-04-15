"""
Agent-based template-level populator that populates NA semantic names.
If agent output is present, we use that, instead of just populating NA semantic names.
"""
from typing import Dict, Any, List
from template_json_builder.models.autopop_dataclasses.pipeline_dataclasses import TemplateModuleLevelContext, ElementModuleLevelOutput
from template_json_builder.autopopulation.autopopulators.template_level_populators import template_level_populator
from template_json_builder.autopopulation import agent_output_utils
from template_json_builder.models.schema_and_code import element_level_properties
from template_json_builder.models.schema_and_code.element_level_properties import AutopopulationModuleTypes
from template_json_builder.models.autopop_dataclasses.prompt_spec import brand_palette
from template_json_builder.autopopulation.autopopulators.utils import element_override_utils
from collections import Counter
import logging
logger = logging.getLogger(__name__)

def get_most_common_value(values_dict: Dict[int, Any]) -> Any:
    """
    Get the most common value from a dict of block values.
    Used when we need ONE representative value for repeating blocks.
    
    Args:
        values_dict: Dict mapping block_index -> value
    
    Returns:
        The most frequently occurring value
    """
    counter = Counter(values_dict.values())
    most_common_value, count = counter.most_common(1)[0]
    return most_common_value


def get_text_semantic_name(
    section_id, 
    element_context, 
    text_semantic_name_grouped_output
):
    element_id = element_context.element_id
    block_type = element_context.block_type if element_context.block_type else 'wwai_base_settings'
    key = (section_id, element_id, block_type)
    assert key in text_semantic_name_grouped_output, "key not found in text_semantic_name_grouped_output"
    
    semantic_name = agent_output_utils.resolve_enum_value(
        text_semantic_name_grouped_output[key],
        brand_palette.TextRole
    )
    return semantic_name


def get_button_semantic_name(
    section_id,
    section_index, 
    element_context, 
    buttons_semantic_name_grouped_output,
    button_color_element_overrides
):
    """
    Get button semantic name derived from button color.
    Supports element-level overrides from ELEMENT_BUTTON_COLOR module.
    """
    # Try to get element-level button color first
    element_level_button_color = element_override_utils.get_element_level_button_color(
        section_id, 
        element_context, 
        button_color_element_overrides
    )
    parent_level_button_color = element_override_utils.get_parent_level_button_color(
        section_index, 
        element_context, 
        buttons_semantic_name_grouped_output
    )
        
    # Choose button color to use
    if isinstance(element_level_button_color, dict):
        # Repeating blocks - pick most common value
        button_color = get_most_common_value(element_level_button_color)
    elif element_level_button_color is not None:
        # Non-repeating override
        button_color = element_level_button_color
    else:
        # No override, use parent
        button_color = parent_level_button_color
    
    assert button_color is not None, ("Button color is None", section_id, element_context.element_id, element_context.block_type, element_level_button_color, parent_level_button_color)

    # Convert button color to semantic name (ButtonVariant enum)
    button_semantic = agent_output_utils.resolve_enum_value(
        button_color,
        brand_palette.ButtonVariant
    )
    return button_semantic



class AgentOrDefaultSemanticNameTemplateLevelPopulator(template_level_populator.TemplateLevelPopulator):
    """
    Agentic version of the template-level populator that populates NA semantic names.
    If agent output is present, we use that, instead of just populating NA semantic names.
    """
    
    def __init__(self, module_name: str):
        super().__init__(module_name)
    
    def populate_template_module_settings(
        self, 
        template_context: TemplateModuleLevelContext,
        providers: Dict[str, Any],
        agents_output: Dict[str, Any]
    ) -> Dict[str, List[ElementModuleLevelOutput]]:
        """
        Agentic version of the template-level populator that populates NA semantic names.
        If agent output is present, we use that, instead of just populating NA semantic names.
        
        Args:
            template_context: The template context containing section module contexts
            agents_output: Agent-level outputs
            providers: Providers
        Returns:
            SectionAgentsOutput with NA semantic names
        """ 
        # Both button color and text semantic name should run for agentic semantic name to work.
        if self.module_name not in agents_output or AutopopulationModuleTypes.ELEMENT_BUTTON_COLOR.value not in agents_output:
            logger.info(f"Running Copy Populator for: {self.module_name}")
            no_op_results = template_level_populator.DefaultEmptySemanticNameTemplateLevelPopulator(self.module_name).populate_template_module_settings(
                template_context,
                providers,
                agents_output
            )
            return no_op_results

        # Create a dictionary to store section element outputs for this module.
        section_keyed_outputs = {}
        extract_semantic_names = False
        text_semantic_name_grouped_output, buttons_semantic_name_grouped_output = None, None
        button_color_element_overrides = {}

        btn_color_module_type = AutopopulationModuleTypes.ELEMENT_BUTTON_COLOR.value
        if self.module_name in agents_output and btn_color_module_type in agents_output:
            extract_semantic_names = True
            text_semantic_name_grouped_output = agent_output_utils.group_text_semantic_names(
                agents_output[self.module_name]
            )
            buttons_semantic_name_grouped_output = agent_output_utils.group_button_color_types(
                agents_output[AutopopulationModuleTypes.ELEMENT_BUTTON_COLOR.value]
            )
            # Extract element-level button color overrides
            button_color_element_overrides = element_override_utils.extract_element_overrides(
                AutopopulationModuleTypes.ELEMENT_BUTTON_COLOR.value,
                agents_output
            )
        
        # Process the module using the populator.
        for section_context in template_context.sections:
            section_id = section_context.section_id
            # logger.info(f"      🔍 Processing section: {section_id} with name: {section_context.section_name}")
            
            # Collect element outputs for this section
            section_element_outputs = []
            for element_context in section_context.element_module_level_context:
                element_semantic_name = 'NA'
                if extract_semantic_names:
                    if element_context.element_type in [
                        element_level_properties.ElementType.TEXT.value,
                        element_level_properties.ElementType.LINK.value,
                        element_level_properties.ElementType.INPUT.value,
                        element_level_properties.ElementType.CHECKBOX.value,
                        element_level_properties.ElementType.DROPDOWN.value,
                    ]:
                        element_semantic_name = get_text_semantic_name(
                            section_id, 
                            element_context, 
                            text_semantic_name_grouped_output
                        )
                    elif element_context.element_type == element_level_properties.ElementType.BUTTON.value:
                        element_semantic_name = get_button_semantic_name(
                            section_id,
                            section_context.section_agent_context.section_index,
                            element_context, 
                            buttons_semantic_name_grouped_output,
                            button_color_element_overrides
                        )
                    else:
                        assert False, f"Element type {element_context.element_type} not supported for semantic name inference"
            
                element_output = ElementModuleLevelOutput(
                    element_id=element_context.element_id,
                    element_type=element_context.element_type,
                    block_type=element_context.block_type,
                    module_name=self.module_name,
                    metadata={'semantic_name': element_semantic_name}
                )
                section_element_outputs.append(element_output)

            # Store section outputs
            if section_id not in section_keyed_outputs:
                section_keyed_outputs[section_id] = []
                section_keyed_outputs[section_id].extend(section_element_outputs)
        return section_keyed_outputs
