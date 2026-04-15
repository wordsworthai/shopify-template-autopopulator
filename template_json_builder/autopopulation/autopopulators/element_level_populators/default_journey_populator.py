"""
Populator for default copy base module settings.
"""

from .base_module_populator import ModulePopulator
from template_json_builder.models.autopop_dataclasses.section_autopopulation import SectionAndBlockSettings
from template_json_builder.models.autopop_dataclasses.pipeline_dataclasses import ElementModuleLevelContext
from typing import Dict, Any


class DefaultJourneyPopulator(ModulePopulator):
    """
    Populator for default copy base module settings.
    """
    
    def __init__(self, module_name: str):
        super().__init__()
        self.module_name = module_name
    
    def populate_module_settings(
        self, 
        element_module_context: ElementModuleLevelContext,
        providers: Dict[str, Any]
    ) -> SectionAndBlockSettings:
        """
        Populate default journey module settings.
        For now, just copy existing values.
        """
        settings_copy = self._copy_settings(element_module_context.module_settings)

        for setting_key in settings_copy.section_settings.keys():
            settings_copy.section_settings[setting_key] = "#"
        
        for template_block_setting in settings_copy.template_block_settings:
            for setting_key in template_block_setting.values.keys():
                template_block_setting.values[setting_key] = "#"

        return settings_copy
