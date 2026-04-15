"""
Real population registry profile.
Full autopopulation with brand styling and content generation.
This is the default configuration with all features enabled.
"""
from template_json_builder.models.schema_and_code.element_level_properties import AutopopulationModuleTypes
from template_json_builder.autopopulation.autopopulators.module_registry.types import ModuleRegistryEntry, ModuleScope
from template_json_builder.autopopulation.autopopulators.element_level_populators import DefaultCopyBasePopulator
from template_json_builder.autopopulation.autopopulators.element_level_populators import DefaultLayoutPropertiesPopulator
from template_json_builder.autopopulation.autopopulators.element_level_populators import DefaultLayoutFontSizePropertiesPopulator
from template_json_builder.autopopulation.autopopulators.template_level_populators.agent_semantic_name_template_level_populator import AgentOrDefaultSemanticNameTemplateLevelPopulator
from template_json_builder.autopopulation.autopopulators.section_level_populators.agent_section_level_populator import AgentOrCopySectionPopulator
from template_json_builder.autopopulation.autopopulators.template_level_populators.agent_template_level_populator import AgentOrCopyTemplatePopulator
from template_json_builder.autopopulation.autopopulators.element_level_populators.agent_styling_module_populator import AgentStylingModulePopulator


def initialize_development_registry(registry: any) -> None:
    """
    Initialize registry with real population profile.
    Full autopopulation with brand styling and content generation.
    """
    # -----------------   Level 1  -----------------
    # Template scope modules - CONTAINER_COLOR decisions
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.CONTAINER_COLOR,
        scope=ModuleScope.TEMPLATE,
        populator_cls=AgentOrCopyTemplatePopulator,
        description="Template-level container color processing"
    ))
    
    # ----------------Level 2 -----------------
    # Background conditioned element color modules
    # ELEMENT_BUTTON_COLOR, ELEMENT_TEXT_COLOR, ELEMENT_MISC_COLOR, ELEMENT_LINK_COLOR
    
    # These agents run in parallel.
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.ELEMENT_BUTTON_COLOR,
        scope=ModuleScope.TEMPLATE,
        populator_cls=AgentOrCopyTemplatePopulator,
        description="Section-level element color processing (applies to button)"
    ))
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.ELEMENT_TEXT_COLOR,
        scope=ModuleScope.TEMPLATE,
        populator_cls=AgentOrCopyTemplatePopulator,
        description="Section-level element color processing (applies to text, checkbox label)"
    ))
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.ELEMENT_MISC_COLOR,
        scope=ModuleScope.TEMPLATE,
        populator_cls=AgentOrCopyTemplatePopulator,
        description="Section-level element border processing (applies to star, icon, container, tag container, video, image, input, dropdown)"
    ))
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.ELEMENT_INPUT_COLOR,
        scope=ModuleScope.TEMPLATE,
        populator_cls=AgentOrCopyTemplatePopulator,
        description="Section-level element border processing (applies to input, dropdown and checkbox)"
    ))
    
    # -------------------- Level 3 -----------------
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.SEMANTIC_NAME,
        scope=ModuleScope.TEMPLATE,
        populator_cls=AgentOrDefaultSemanticNameTemplateLevelPopulator,
        description="Semantic name inference"
    ))

    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.STYLING_MODULE,
        scope=ModuleScope.ELEMENT,
        populator_cls=AgentStylingModulePopulator,
        description="Typography and decoration from brand style pack"
    ))

    # -------------------- Level 4 -----------------
    # Content modules, we set text.
    
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.CONTENT_TEXT,
        scope=ModuleScope.SECTION,
        populator_cls=AgentOrCopySectionPopulator,
        description="Text-based content generation (headings, body text, CTAs)"
    ))

    # -------------------- Level 5 -----------------
    # Image and Video Content Module, These run in parallel.

    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.CONTENT_IMAGE,
        scope=ModuleScope.SECTION,
        populator_cls=AgentOrCopySectionPopulator,
        description="Image content generation (product images, hero images, etc.)"
    ))
    
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.CONTENT_VIDEO,
        scope=ModuleScope.SECTION,
        populator_cls=AgentOrCopySectionPopulator,
        description="Video content generation (product videos, background videos, etc.)"
    ))

    # -------------------- Level 6 -----------------
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.CONTENT_PRODUCT,
        scope=ModuleScope.SECTION,
        populator_cls=AgentOrCopySectionPopulator,
        description="Product content generation (product images, product videos, etc.)"
    ))

    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.CONTENT_HTML,
        scope=ModuleScope.SECTION,
        populator_cls=AgentOrCopySectionPopulator,
        description="HTML embed content generation (maps, YouTube, etc.)"
    ))

    # -------------------- Level Base -----------------
    # Element scope modules with full functionality
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.CONTENT_DEFAULT,
        scope=ModuleScope.SECTION,
        populator_cls=AgentOrCopySectionPopulator,
        description="Text-based content generation (headings, body text, CTAs)"
    ))


    # Baseline, always copied from the base template.
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.LAYOUT_CONTROL,
        scope=ModuleScope.ELEMENT,
        populator_cls=DefaultCopyBasePopulator,
        description="Layout control settings (alignment, spacing, etc.)"
    ))
    
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.LAYOUT_FONT_SIZE,
        scope=ModuleScope.ELEMENT,
        populator_cls=DefaultLayoutFontSizePropertiesPopulator,
        description="Font size overrides for mobile/desktop"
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
        populator_cls=DefaultCopyBasePopulator,
        description="User flow and CTA destinations"
    ))
    
    registry.register(ModuleRegistryEntry(
        module=AutopopulationModuleTypes.PERFORMANCE,
        scope=ModuleScope.ELEMENT,
        populator_cls=DefaultCopyBasePopulator,
        description="Performance optimizations"
    ))

