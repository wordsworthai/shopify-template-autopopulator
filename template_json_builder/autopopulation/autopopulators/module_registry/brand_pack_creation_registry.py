"""
Brand pack creation registry profile.
Minimal autopopulation, mostly copy-through behavior.
Used when creating brand packs where we don't want to interfere with the process.
"""

from template_json_builder.models.schema_and_code.element_level_properties import AutopopulationModuleTypes
from template_json_builder.autopopulation.autopopulators.module_registry.types import ModuleRegistryEntry, ModuleScope
from template_json_builder.autopopulation.autopopulators.element_level_populators import DefaultCopyBasePopulator
from template_json_builder.autopopulation.autopopulators.template_level_populators.template_level_populator import DefaultCopyTemplatePopulator
from template_json_builder.autopopulation.autopopulators.section_level_populators.section_level_populator import DefaultCopySectionPopulator
from template_json_builder.autopopulation.autopopulators.section_level_populators.section_elements_brand_style_pack_populator import SectionElementsBrandStylePackPopulator
from template_json_builder.autopopulation.autopopulators.section_level_populators.section_level_semantic_name_populator import DefaultSectionLevelSemanticNamePopulator
from template_json_builder.autopopulation.autopopulators.element_level_populators import DefaultJourneyPopulator
from template_json_builder.autopopulation.autopopulators.element_level_populators.styling_module_populator import StylingModulePopulator


def initialize_brand_pack_creation_registry(registry: any) -> None:
    """
    Initialize registry with brand pack creation profile.
    All modules use copy-through populators to avoid interfering with brand pack creation.
    """
    # Template scope modules - CONTAINER_COLOR decisions
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.CONTAINER_COLOR,
        scope=ModuleScope.TEMPLATE,
        populator_cls=DefaultCopyTemplatePopulator,
        description="Template-level container color processing"
    ))
    
    # Section scope modules - ELEMENT_COLOR and ELEMENT_BORDER_COLOR joint processing
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.ELEMENT_TEXT_COLOR,
        scope=ModuleScope.SECTION,
        populator_cls=SectionElementsBrandStylePackPopulator,
        description="Section-level element text color processing"
    ))
    
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.ELEMENT_BUTTON_COLOR,
        scope=ModuleScope.SECTION,
        populator_cls=SectionElementsBrandStylePackPopulator,
        description="Section-level element button color processing"
    ))

    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.ELEMENT_MISC_COLOR,
        scope=ModuleScope.SECTION,
        populator_cls=SectionElementsBrandStylePackPopulator,
        description="Section-level element misc color processing"
    ))

    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.ELEMENT_INPUT_COLOR,
        scope=ModuleScope.SECTION,
        populator_cls=SectionElementsBrandStylePackPopulator,
        description="Section-level element border processing (applies to input, dropdown and checkbox)"
    ))
    
    # Content modules with full functionality
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.CONTENT_DEFAULT,
        scope=ModuleScope.SECTION,
        populator_cls=SectionElementsBrandStylePackPopulator,
        description="Text-based content generation (headings, body text, CTAs)"
    ))
    
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.CONTENT_TEXT,
        scope=ModuleScope.SECTION,
        populator_cls=SectionElementsBrandStylePackPopulator,
        description="Text-based content generation (headings, body text, CTAs)"
    ))
    
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.CONTENT_IMAGE,
        scope=ModuleScope.ELEMENT,
        populator_cls=DefaultCopySectionPopulator,
        description="Image content generation (product images, hero images, etc.)"
    ))
    
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.CONTENT_VIDEO,
        scope=ModuleScope.SECTION,
        populator_cls=DefaultCopySectionPopulator,
        description="Video content generation (product videos, background videos, etc.)"
    ))

    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.CONTENT_PRODUCT,
        scope=ModuleScope.SECTION,
        populator_cls=DefaultCopySectionPopulator,
        description="Product content generation (product images, product videos, etc.)"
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
        populator_cls=DefaultSectionLevelSemanticNamePopulator,
        description="Semantic name inference"
    ))
    
    # Element scope modules with full functionality
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.LAYOUT_CONTROL,
        scope=ModuleScope.ELEMENT,
        populator_cls=DefaultCopyBasePopulator,
        description="Layout control settings (alignment, spacing, etc.)"
    ))
    
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.LAYOUT_FONT_SIZE,
        scope=ModuleScope.ELEMENT,
        populator_cls=StylingModulePopulator,
        description="Font size overrides for mobile/desktop"
    ))
    
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.STYLING_MODULE,
        scope=ModuleScope.ELEMENT,
        populator_cls=StylingModulePopulator,
        description="Typography and decoration from brand style pack"
    ))
    
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.ADA,
        scope=ModuleScope.ELEMENT,
        populator_cls=DefaultCopyBasePopulator,
        description="Accessibility validation and fixes"
    ))
    
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.JOURNEY,
        scope=ModuleScope.ELEMENT,
        populator_cls=DefaultJourneyPopulator,
        description="User flow and CTA destinations"
    ))
    
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.PERFORMANCE,
        scope=ModuleScope.ELEMENT,
        populator_cls=DefaultCopyBasePopulator,
        description="Performance optimizations"
    ))
