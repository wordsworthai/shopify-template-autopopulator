"""
Base class for module-specific populators.
"""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
from template_json_builder.models.autopop_dataclasses.section_autopopulation import SectionAndBlockSettings
from template_json_builder.autopopulation.autopopulators.copy_utils import deep_copy_settings
from template_json_builder.models.autopop_dataclasses.pipeline_dataclasses import ElementModuleLevelContext


class ModulePopulator(ABC):
    """
    Base class for populating settings for a specific module type.
    """
    
    def __init__(self):
        self.module_name: str = self.__class__.__name__.replace("Populator", "").upper()
    
    @abstractmethod
    def populate_module_settings(
        self, 
        element_module_context: ElementModuleLevelContext,
        providers: Dict[str, Any]
    ) -> SectionAndBlockSettings:
        """
        Populate settings for this specific module.
        
        Args:
            element_module_context: The element module context
            providers: The providers
            
        Returns:
            Populated settings for this module
        """
        pass
    
    def _copy_settings(self, settings: SectionAndBlockSettings) -> SectionAndBlockSettings:
        """
        Create a deep copy of settings.
        
        Args:
            settings: Settings to copy
            
        Returns:
            Copied settings
        """
        return deep_copy_settings(settings)
