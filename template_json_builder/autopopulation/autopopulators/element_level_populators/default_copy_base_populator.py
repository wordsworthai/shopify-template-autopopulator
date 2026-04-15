"""
Populator for default copy base module settings.
"""

from .base_module_populator import ModulePopulator
from template_json_builder.models.autopop_dataclasses.section_autopopulation import SectionAndBlockSettings
from template_json_builder.models.autopop_dataclasses.pipeline_dataclasses import ElementModuleLevelContext
from typing import Dict, Any


class DefaultCopyBasePopulator(ModulePopulator):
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
        Populate default copy base module settings.
        For now, just copy existing values.
        """
        # First pass: just copy existing default copy base settings
        return self._copy_settings(element_module_context.module_settings)
