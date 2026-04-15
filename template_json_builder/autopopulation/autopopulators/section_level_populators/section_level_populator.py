"""
Base class for section-level module populators.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Tuple, List, Optional
from template_json_builder.models.autopop_dataclasses.pipeline_dataclasses import SectionModuleLevelContext, ElementModuleLevelOutput
from template_json_builder.autopopulation.autopopulators.copy_utils import deep_copy_settings


class SectionLevelPopulator(ABC):
    """
    Base class for populating settings for section-level modules.
    """
    
    def __init__(self, module_name: str):
        self.module_name = module_name
    
    @abstractmethod
    def populate_section_module_settings(
        self, 
        section_context: SectionModuleLevelContext,
        providers: Dict[str, Any] = {},
        agents_output: Dict[str, Any] = {}
    ) -> List[ElementModuleLevelOutput]:
        """
        Populate settings for this specific section-level module.
        
        Args:
            section_context: The section context containing element module contexts
            agents_output: Agents output
            providers: Providers
        Returns:
            SectionAgentsOutput with decisions from this module
        """
        pass


class DefaultCopySectionPopulator(SectionLevelPopulator):
    """
    Default section-level populator that copies through settings.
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
        Copy through section module settings without modification.
        
        Args:
            section_context: The section context containing element module contexts
            agents_output: Agents output
            providers: Providers
        Returns:
            SectionAgentsOutput with copied settings
        """ 
        # Collect element outputs for this module
        module_element_outputs = []
        for element_context in section_context.element_module_level_context:
            generated_module_settings  = deep_copy_settings(element_context.module_settings)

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


class DefaultEmptySemanticNameSectionPopulator(SectionLevelPopulator):
    """
    Default section-level populator that copies through settings.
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
        Copy through section module settings without modification.
        
        Args:
            section_context: The section context containing element module contexts
            agents_output: Agents output
            providers: Providers
        Returns:
            SectionAgentsOutput with copied settings
        """ 
        # Collect element outputs for this module
        module_element_outputs = []
        for element_context in section_context.element_module_level_context:
            # Create element output with the processed module settings
            element_output = ElementModuleLevelOutput(
                element_id=element_context.element_id,
                element_type=element_context.element_type,
                block_type=element_context.block_type,
                module_name=self.module_name,
                module_settings={'semantic_name': 'NA'}
            )
            module_element_outputs.append(element_output)
        
        # Add to module level outputs
        return module_element_outputs