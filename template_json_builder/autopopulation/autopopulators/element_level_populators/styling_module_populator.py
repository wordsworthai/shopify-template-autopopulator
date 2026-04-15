"""
Populator for default copy base module settings.
"""

from .base_module_populator import ModulePopulator
from template_json_builder.models.autopop_dataclasses.section_autopopulation import SectionAndBlockSettings
from template_json_builder.models.autopop_dataclasses.pipeline_dataclasses import ElementModuleLevelContext
from typing import Dict, Any
from template_json_builder.models.schema_and_code import element_level_properties
from template_json_builder.models.autopop_dataclasses.prompt_spec.brand_palette import TextRole, ButtonVariant
from .utils.styling_utils import validate_styling_module_inputs, apply_element_properties_to_copy_settings
from template_json_builder.autopopulation.autopopulators.utils.brand_palette_utils import get_brand_palette_provider_for_section


class StylingModulePopulator(ModulePopulator):
    """
    Populator for styling module settings.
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
        Populate styling module settings.
        For now, just copy existing values.
        """
        validate_styling_module_inputs(element_module_context)

        element_type = element_module_context.element_type
        element_semantic_name = element_module_context.element_semantic_metadata.get('semantic_name')
        module_element_properties = element_module_context.element_properties
        
        brand_style_pack_provider = get_brand_palette_provider_for_section(providers)
        resolved = {}
        if element_type == element_level_properties.ElementType.TEXT.value: 
            resolved = brand_style_pack_provider.populate_text_open_fields(
                semantic_name=TextRole(element_semantic_name),
                element_info=element_module_context.element_codegen_config.element_data.element_info,
                raise_on_missing=False
            )
        else:
            resolved = brand_style_pack_provider.populate_button_open_fields(
                semantic_name=ButtonVariant(element_semantic_name),
                element_info=element_module_context.element_codegen_config.element_data.element_info
            )
        

        copy_settings = self._copy_settings(element_module_context.module_settings)
        
        apply_element_properties_to_copy_settings(
            element_module_context=element_module_context,
            module_element_properties=module_element_properties,
            resolved=resolved,
            copy_settings=copy_settings
        )

        return copy_settings