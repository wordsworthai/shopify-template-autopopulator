"""
Base class for template-level module populators.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Tuple, List
from template_json_builder.models.autopop_dataclasses.pipeline_dataclasses import TemplateModuleLevelContext, ElementModuleLevelOutput
from template_json_builder.autopopulation.autopopulators.copy_utils import deep_copy_settings
import logging
logger = logging.getLogger(__name__)

class TemplateLevelPopulator(ABC):
    """
    Base class for populating settings for template-level modules.
    """
    
    def __init__(self, module_name: str):
        self.module_name = module_name
    
    @abstractmethod
    def populate_template_module_settings(
        self, 
        template_context: TemplateModuleLevelContext,
        providers: Dict[str, Any],    
        agents_output: Dict[str, Any]
    ) -> Dict[str, List[ElementModuleLevelOutput]]:
        """
        Populate settings for this specific template-level module.
        
        Args:
            template_context: The template context containing section module contexts
            providers: Providers
            agents_output: Agents output
        Returns:
            TemplateAgentsOutput with decisions from this module
        """
        pass


class DefaultCopyTemplatePopulator(TemplateLevelPopulator):
    """
    Default template-level populator that copies through settings.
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
        Copy through template module settings without modification.
        
        Args:
            template_context: The template context containing section module contexts
            providers: Providers
            agents_output: Output from agents run in parallel
        Returns:
            TemplateAgentsOutput with copied settings
        """
        # Create a dictionary to store section element outputs for this module.
        section_keyed_outputs = {}
        # Process the module using the populator.
        for section_context in template_context.sections:
            section_id = section_context.section_id
            # logger.info(f"      🔍 Processing section: {section_id} with name: {section_context.section_name}")
            
            # Collect element outputs for this section
            section_element_outputs = []
            for element_context in section_context.element_module_level_context:
                # Populate module settings for this element.
                generated_module_settings  = deep_copy_settings(element_context.module_settings)

                # Create element output with the processed module settings
                element_output = ElementModuleLevelOutput(
                    element_id=element_context.element_id,
                    element_type=element_context.element_type,
                    block_type=element_context.block_type,
                    module_name=self.module_name,
                    module_settings=generated_module_settings
                )
                section_element_outputs.append(element_output)
            
            # Store section outputs
            if section_id not in section_keyed_outputs:
                section_keyed_outputs[section_id] = []
            section_keyed_outputs[section_id].extend(section_element_outputs)
        return section_keyed_outputs


class DefaultEmptySemanticNameTemplateLevelPopulator(TemplateLevelPopulator):
    """
    Default section-level populator that copies through settings.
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
        Copy through template module settings without modification.
        
        Args:
            template_context: The template context containing section module contexts
            template_agents_output: Template-level outputs
            providers: Providers
        Returns:
            SectionAgentsOutput with copied settings
        """ 
        # Create a dictionary to store section element outputs for this module.
        section_keyed_outputs = {}
        # Process the module using the populator.
        for section_context in template_context.sections:
            section_id = section_context.section_id
            # logger.info(f"      🔍 Processing section: {section_id} with name: {section_context.section_name}")
            
            # Collect element outputs for this section
            section_element_outputs = []
            for element_context in section_context.element_module_level_context:
                element_output = ElementModuleLevelOutput(
                    element_id=element_context.element_id,
                    element_type=element_context.element_type,
                    block_type=element_context.block_type,
                    module_name=self.module_name,
                    metadata={'semantic_name': 'NA'}
                )
                section_element_outputs.append(element_output)

            # Store section outputs
            if section_id not in section_keyed_outputs:
                section_keyed_outputs[section_id] = []
                section_keyed_outputs[section_id].extend(section_element_outputs)
        return section_keyed_outputs