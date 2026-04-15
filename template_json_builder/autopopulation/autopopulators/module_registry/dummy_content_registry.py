"""
Dummy content registry profile.
Content generation enabled, styling copy-through.
Used when creating dummy content without real brand styling.
"""

from template_json_builder.models.schema_and_code.element_level_properties import AutopopulationModuleTypes
from template_json_builder.autopopulation.autopopulators.module_registry.types import ModuleRegistryEntry, ModuleScope
from template_json_builder.autopopulation.autopopulators.element_level_populators import DefaultCopyBasePopulator
from template_json_builder.autopopulation.autopopulators.template_level_populators.template_level_populator import DefaultCopyTemplatePopulator
from template_json_builder.autopopulation.autopopulators.section_level_populators.section_level_populator import DefaultCopySectionPopulator
from template_json_builder.autopopulation.autopopulators.section_level_populators.section_elements_brand_style_pack_populator import SectionElementsBrandStylePackPopulator


def initialize_dummy_content_registry(registry: any) -> None:
    """
    Initialize registry with dummy content profile.
    Content generation enabled, styling modules use copy-through.
    """
    # Template scope - copy-through
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.CONTAINER_COLOR,
        scope=ModuleScope.TEMPLATE,
        populator_cls=DefaultCopyTemplatePopulator,
        description="Template-level container color processing (copy-through)"
    ))
    
    # Section scope - copy-through for styling, content generation for content
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.ELEMENT_BUTTON_COLOR,
        scope=ModuleScope.SECTION,
        populator_cls=DefaultCopySectionPopulator,
        description="Section-level element color processing (copy-through)"
    ))
    
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.ELEMENT_TEXT_COLOR,
        scope=ModuleScope.SECTION,
        populator_cls=DefaultCopySectionPopulator,
        description="Section-level element text color processing (copy-through)"
    ))

    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.ELEMENT_INPUT_COLOR,
        scope=ModuleScope.SECTION,
        populator_cls=DefaultCopySectionPopulator,
        description="Section-level element border processing (applies to input, dropdown and checkbox)"
    ))
    

    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.ELEMENT_MISC_COLOR,
        scope=ModuleScope.SECTION,
        populator_cls=DefaultCopySectionPopulator,
        description="Section-level element misc color processing (copy-through)"
    ))
    
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.CONTENT_DEFAULT,
        scope=ModuleScope.SECTION,
        populator_cls=SectionElementsBrandStylePackPopulator,
        description="Text-based content generation (enabled)"
    ))
    
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.CONTENT_TEXT,
        scope=ModuleScope.SECTION,
        populator_cls=SectionElementsBrandStylePackPopulator,
        description="Text-based content generation (enabled)"
    ))
    
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.CONTENT_IMAGE,
        scope=ModuleScope.ELEMENT,
        populator_cls=DefaultCopyBasePopulator,
        description="Image content generation (copy-through)"
    ))
    
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.CONTENT_VIDEO,
        scope=ModuleScope.SECTION,
        populator_cls=DefaultCopySectionPopulator,
        description="Video content generation (copy-through)"
    ))

    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.CONTENT_PRODUCT,
        scope=ModuleScope.SECTION,
        populator_cls=DefaultCopySectionPopulator,
        description="Product content generation (copy-through)"
    ))

    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.CONTENT_HTML,
        scope=ModuleScope.SECTION,
        populator_cls=DefaultCopySectionPopulator,
        description="HTML embed content generation (maps, YouTube, etc.)"
    ))
    
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.SEMANTIC_NAME,
        scope=ModuleScope.SECTION,
        populator_cls=DefaultCopySectionPopulator,
        description="Semantic name inference (copy-through)"
    ))
    
    # Element scope - copy-through for styling
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.LAYOUT_CONTROL,
        scope=ModuleScope.ELEMENT,
        populator_cls=DefaultCopyBasePopulator,
        description="Layout control settings (copy-through)"
    ))
    
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.LAYOUT_FONT_SIZE,
        scope=ModuleScope.ELEMENT,
        populator_cls=DefaultCopyBasePopulator,
        description="Font size overrides (copy-through)"
    ))
    
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.STYLING_MODULE,
        scope=ModuleScope.ELEMENT,
        populator_cls=DefaultCopyBasePopulator,
        description="Typography and decoration (copy-through)"
    ))
    
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.ADA,
        scope=ModuleScope.ELEMENT,
        populator_cls=DefaultCopyBasePopulator,
        description="Accessibility validation (copy-through)"
    ))
    
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.JOURNEY,
        scope=ModuleScope.ELEMENT,
        populator_cls=DefaultCopyBasePopulator,
        description="User flow and CTA destinations (copy-through)"
    ))
    
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.PERFORMANCE,
        scope=ModuleScope.ELEMENT,
        populator_cls=DefaultCopyBasePopulator,
        description="Performance optimizations (copy-through)"
    ))
