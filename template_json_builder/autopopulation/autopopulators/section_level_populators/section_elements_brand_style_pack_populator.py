from template_json_builder.autopopulation.autopopulators.section_level_populators.section_level_populator import SectionLevelPopulator
from template_json_builder.models.autopop_dataclasses.pipeline_dataclasses import SectionModuleLevelContext, ElementModuleLevelOutput
from template_json_builder.autopopulation.autopopulators.copy_utils import deep_copy_settings
from typing import Dict, Any, Tuple, List, Optional
from template_json_builder.autopopulation.autopopulators.element_level_populators.utils.styling_utils import apply_element_properties_to_copy_settings
from template_json_builder.models.schema_and_code import element_level_properties
from template_json_builder.utils.section_metadata_providers.brand_palette.provider import BrandStylesProvider
from template_json_builder.models.autopop_dataclasses.pipeline_dataclasses import ElementModuleLevelContext
from template_json_builder.autopopulation.autopopulators.element_level_populators.utils.styling_utils import infer_semantic_name
from template_json_builder.autopopulation.autopopulators.utils.brand_palette_utils import get_brand_palette_provider_for_section

def get_text_and_color_open_fields(
    brand_style_pack_provider: BrandStylesProvider,
    element_context: ElementModuleLevelContext,
) -> Dict[str, Any]:
    """
    Get the text and color open fields for the element context.
    """
    # The field names should match with those in ELP.
    resolved_open_fields_mapping = {}
    semantic_name = infer_semantic_name(
        element_context.element_id, 
        element_context.element_type
    )
    
    if element_context.element_type == element_level_properties.ElementType.BUTTON.value:
        button_backgrounds = brand_style_pack_provider.get_all_button_colors()
        button_text = brand_style_pack_provider.get_all_button_content()

        color = button_backgrounds.get(semantic_name)

        if color is None:
            color = "rgb(0, 0, 0)"
        text = button_text.get(semantic_name)
        if text is None:
            text = "DEFAULT TEXT: {}".format(semantic_name)

        resolved_open_fields_mapping.update({'background-color': color})
        resolved_open_fields_mapping.update({'text-content': text})
        
    elif element_context.element_type == element_level_properties.ElementType.TEXT.value:
        text_font_colors = brand_style_pack_provider.get_all_text_colors()
        text_text = brand_style_pack_provider.get_all_text_content()

        color = text_font_colors.get(semantic_name)
        if color is None:
            color = "rgb(0, 0, 0)"  
        text = text_text.get(semantic_name)
        if text is None:
            text = "DEFAULT TEXT: {}".format(semantic_name)
    
        resolved_open_fields_mapping.update({'color': color})
        resolved_open_fields_mapping.update({'text-content': text})
    else:
        assert False, f"Element type {element_context.element_type} not supported"
    
    return resolved_open_fields_mapping


class SectionElementsBrandStylePackPopulator(SectionLevelPopulator):
    """
    Section-level populator that uses the brand pack to populate the element color settings.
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
        brand_style_pack_provider = get_brand_palette_provider_for_section(providers)
        for element_context in section_context.element_module_level_context:
            resolved_open_fields_mapping = get_text_and_color_open_fields(
                brand_style_pack_provider=brand_style_pack_provider,
                element_context=element_context
            )

            copy_settings = deep_copy_settings(element_context.module_settings)
            apply_element_properties_to_copy_settings(
                element_module_context=element_context,
                module_element_properties=element_context.element_properties,
                resolved=resolved_open_fields_mapping,
                copy_settings=copy_settings
            )
            # Create element output with the processed module settings
            element_output = ElementModuleLevelOutput(
                element_id=element_context.element_id,
                element_type=element_context.element_type,
                block_type=element_context.block_type,
                module_name=self.module_name,
                module_settings=copy_settings
            )
            module_element_outputs.append(element_output)
        
        # Add to module level outputs
        return module_element_outputs