from template_json_builder.autopopulation.autopopulators.section_level_populators import section_level_populator
from typing import Dict, Any, List, Callable
from template_json_builder.models.autopop_dataclasses.pipeline_dataclasses import SectionModuleLevelContext, ElementModuleLevelOutput
from template_json_builder.autopopulation.autopopulators.copy_utils import deep_copy_settings
from template_json_builder.models.schema_and_code.element_level_properties import AutopopulationModuleTypes
from template_json_builder.autopopulation import agent_output_utils
from template_json_builder.autopopulation.autopopulators.utils import agent_value_setter_utils
import logging
logger = logging.getLogger(__name__)


def _get_grouped_content(
    module_name: str,
    section_id: str,
    agents_output: Dict[str, Any],
    group_fn: Callable,
):
    """Get grouped content from agents_output with debug logging on failure."""
    try:
        raw = agents_output[module_name][section_id]
        grouped = group_fn(raw)
        return grouped
    except KeyError as e:
        msg = (
            f"[{module_name}] KeyError for section_id={section_id} "
            f"available={list(agents_output[module_name].keys())}. "
            "Agent only populates sections with elements; populator should fallback to copy when section_id missing."
        )
        raise AssertionError(msg) from e
    except (ValueError, AssertionError) as e:
        raise


def apply_image_content(element_context, agent_grouped_response):
    element_id = element_context.element_id
    block_type = element_context.block_type if element_context.block_type else 'wwai_base_settings'
    image_element_found = True
    if element_context.block_type is None:
        key = (element_id, block_type, -1)
        if key not in agent_grouped_response:
            image_element_found = False
    else:
        for index in range(element_context.element_agent_context.block_size):
            key = (element_id, block_type, index)
            if key not in agent_grouped_response:
                image_element_found = False
                break

    if not image_element_found:
        logger.warning(f"NOT FOUND IMAGE ELEMENT {element_id} {block_type}")
        return deep_copy_settings(element_context.module_settings)
    
    cpy_settings = deep_copy_settings(element_context.module_settings)
    generated_settings = agent_value_setter_utils.set_image_content_for_section_or_blocks(
        cpy_settings,
        element_context,
        agent_grouped_response
    )
    return generated_settings


def apply_video_content(element_context, agent_grouped_response):
    element_id = element_context.element_id
    block_type = element_context.block_type if element_context.block_type else 'wwai_base_settings'
    video_element_found = True
    if element_context.block_type is None:
        key = (element_id, block_type, -1)
        if key not in agent_grouped_response:
            video_element_found = False
    else:
        for index in range(element_context.element_agent_context.block_size):
            key = (element_id, block_type, index)
            if key not in agent_grouped_response:
                video_element_found = False
                break
    if not video_element_found:
        logger.warning(f"NOT FOUND VIDEO ELEMENT {element_id} {block_type}")
        return deep_copy_settings(element_context.module_settings)

    cpy_settings = deep_copy_settings(element_context.module_settings)
    generated_settings = agent_value_setter_utils.set_video_content_for_section_or_blocks(
        cpy_settings,
        element_context,
        agent_grouped_response
    )
    return generated_settings


def apply_product_content(element_context, agent_grouped_response):
    element_id = element_context.element_id
    block_type = element_context.block_type if element_context.block_type else 'wwai_base_settings'
    if element_context.block_type is None:
        key = (element_id, block_type, -1)
        assert key in agent_grouped_response, "product/section/ key not found in agent_grouped_response"
    else:
        for index in range(element_context.element_agent_context.block_size):
            key = (element_id, block_type, index)
            assert key in agent_grouped_response, "product/block/ key not found in agent_grouped_response"

    cpy_settings = deep_copy_settings(element_context.module_settings)
    generated_settings = agent_value_setter_utils.set_content_for_section_or_blocks(
        cpy_settings,
        element_context,
        agent_grouped_response
    )
    return generated_settings


def apply_text_content(element_context, agent_grouped_response):
    element_id = element_context.element_id
    block_type = element_context.block_type if element_context.block_type else 'wwai_base_settings'
    if element_context.block_type is None:
        key = (element_id, block_type, -1)
        assert key in agent_grouped_response, "text/section/ key not found in agent_grouped_response "
    else:
        for index in range(element_context.element_agent_context.block_size):
            key = (element_id, block_type, index)
            assert key in agent_grouped_response, "text/block/ key not found in agent_grouped_response"

    cpy_settings = deep_copy_settings(element_context.module_settings)
    generated_settings = agent_value_setter_utils.set_content_for_section_or_blocks(
        cpy_settings,
        element_context,
        agent_grouped_response,
        value_type="text"
    )
    return generated_settings


def apply_html_content(element_context, agent_grouped_response):
    """Apply HTML embed content (maps, YouTube, etc.) to element."""
    element_id = element_context.element_id
    block_type = element_context.block_type if element_context.block_type else 'wwai_base_settings'
    if element_context.block_type is None:
        key = (element_id, block_type, -1)
        assert key in agent_grouped_response, "html/section/ key not found in agent_grouped_response"
    else:
        for index in range(element_context.element_agent_context.block_size):
            key = (element_id, block_type, index)
            assert key in agent_grouped_response, "html/block/ key not found in agent_grouped_response"

    cpy_settings = deep_copy_settings(element_context.module_settings)
    generated_settings = agent_value_setter_utils.set_content_for_section_or_blocks(
        cpy_settings,
        element_context,
        agent_grouped_response,
        value_type="html"
    )
    return generated_settings


def get_generated_value_setting(element_context, agent_grouped_response, module_name):
    if module_name == AutopopulationModuleTypes.CONTENT_TEXT.value:
        return apply_text_content(element_context, agent_grouped_response)
    elif module_name == AutopopulationModuleTypes.CONTENT_IMAGE.value:
        return apply_image_content(element_context, agent_grouped_response)
    elif module_name == AutopopulationModuleTypes.CONTENT_VIDEO.value:
        return apply_video_content(element_context, agent_grouped_response)
    elif module_name == AutopopulationModuleTypes.CONTENT_PRODUCT.value:
        return apply_product_content(element_context, agent_grouped_response)
    elif module_name == AutopopulationModuleTypes.CONTENT_HTML.value:
        return apply_html_content(element_context, agent_grouped_response)
    elif module_name == AutopopulationModuleTypes.CONTENT_DEFAULT.value:
        return deep_copy_settings(element_context.module_settings)
    else:
        raise ValueError(f"Module name {module_name} is not allowed in section level populator.")


class AgentOrCopySectionPopulator(section_level_populator.SectionLevelPopulator):
    """
    Agentic version of the section-level populator that copies through settings.
    If agent output is available, we use that, instead of just copying.
    """
    
    def __init__(self, module_name: str):
        super().__init__(module_name)
    
    def populate_section_module_settings(
        self, 
        section_context: SectionModuleLevelContext,
        providers: Dict[str, Any] = {},
        agents_output: Dict[str, Any] = {}
    ) -> List[ElementModuleLevelOutput]:
        """
        Agentic version of the section-level populator that copies through settings.
        If agent output is available, we use that, instead of just copying.
        
        Args:
            section_context: The section context containing element module contexts
            agents_output: Agent-level outputs
            providers: Providers
        Returns:
            SectionAgentsOutput with copied settings
        """ 
        if self.module_name not in agents_output:
            logger.info(f"Running copy populator for {self.module_name}")
            no_op_results = section_level_populator.DefaultCopySectionPopulator(self.module_name).populate_section_module_settings(
                section_context,
                providers,
                agents_output
            )
            return no_op_results

        section_id = section_context.section_id

        # Agent only populates sections with elements (e.g. HTML for sections with maps).
        # Sections without elements get copy-through.
        if section_id not in agents_output[self.module_name]:
            no_op_results = section_level_populator.DefaultCopySectionPopulator(self.module_name).populate_section_module_settings(
                section_context,
                providers,
                agents_output
            )
            return no_op_results

        grouped_response = None
        if self.module_name == AutopopulationModuleTypes.CONTENT_DEFAULT.value:
            grouped_response = None
        elif self.module_name == AutopopulationModuleTypes.CONTENT_IMAGE.value:
            grouped_response = _get_grouped_content(
                self.module_name,
                section_id,
                agents_output,
                agent_output_utils.group_image_content,
            )
        elif self.module_name == AutopopulationModuleTypes.CONTENT_VIDEO.value:
            grouped_response = _get_grouped_content(
                self.module_name,
                section_id,
                agents_output,
                agent_output_utils.group_video_content,
            )
        elif self.module_name == AutopopulationModuleTypes.CONTENT_PRODUCT.value:
            grouped_response = _get_grouped_content(
                self.module_name,
                section_id,
                agents_output,
                agent_output_utils.group_product_content,
            )
        elif self.module_name == AutopopulationModuleTypes.CONTENT_TEXT.value:
            grouped_response = _get_grouped_content(
                self.module_name,
                section_id,
                agents_output,
                agent_output_utils.group_text_content,
            )
        elif self.module_name == AutopopulationModuleTypes.CONTENT_HTML.value:
            grouped_response = _get_grouped_content(
                self.module_name,
                section_id,
                agents_output,
                agent_output_utils.group_html_content,
            )
        else:
            raise ValueError(f"Module name {self.module_name} is not allowed in section level populator.")

        # Collect element outputs for this module
        module_element_outputs = []
        for element_context in section_context.element_module_level_context:
            generated_module_settings = get_generated_value_setting(
                element_context, 
                grouped_response, 
                self.module_name
            )
            # Create element output with the processed module settings
            element_output = ElementModuleLevelOutput(
                element_id=element_context.element_id,
                element_type=element_context.element_type,
                block_type=element_context.block_type,
                module_name=self.module_name,
                module_settings=generated_module_settings
            )
            module_element_outputs.append(element_output)
        
        # Add to module level outputs
        return module_element_outputs
