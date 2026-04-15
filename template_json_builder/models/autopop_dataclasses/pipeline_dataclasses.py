"""
Pipeline dataclasses for the Context → Outputs.
"""

from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from template_json_builder.models.autopop_dataclasses.section_autopopulation import SectionAndBlockSettings
from template_json_builder.models.schema_and_code.section_schema_properties import SectionElementDef
from template_json_builder.models.schema_and_code.element_level_properties import ElementPropertyInfo
from template_json_builder.models.autopop_dataclasses.prompt_spec.prompt_dataclasses_media import Device, MediaDeviceSpecificMetadata

# ============================================================================
# CONTEXTS (Read-only inputs)
# ============================================================================


class ElementAgentContext(BaseModel):
    """
    Element-level agent context for autopopulation.
    """
    # Unique identifer for the parent of the given element, comes from layout parent metadata provider.
    parent_element_id: str = Field(description= "element id of the parent element, is N/A for outer_containers")
    parent_element_block_type: str = Field(description= "block type of the parent element, is N/A for outer_containers")

    # The character length in original input template json.
    max_word_count: Optional[int] = Field(default=None, description= "maximum number of words for that element")
    max_character_count: Optional[int] = Field(default=None, description= "maximum number of characters for that element")
    
    # The font size in original input template json.
    reference_font_size: Optional[int] = Field(default=None, description= "the font size in original input template json")

    # The media related metadata, Only set for media fields.
    media_metadata: Optional[Dict[Device, MediaDeviceSpecificMetadata]] = Field(
        default=None,
        description="the metadata of the media, helpful for generating recommendation."
    )

    # Used for content generation to generate different content output for different 
    # entries inside a block.
    block_size: int = Field(default=-1, description="The block size in case block type is defined")


class ElementModuleLevelContext(BaseModel):
    """
    Element-level context for autopopulation.
    """
    # The fields that are used to identify the element.
    element_id: str = Field(..., description="Element identifier")
    block_type: Optional[str] = Field(None, description="Block type (button, text, image, etc.)")
    element_type: str = Field(..., description="Element type (button, text, image, etc.)")

    # The name of the module that is being processed. Useful for debugging.
    module_name: str = Field(..., description="Module name")

    # The semantic metadata for the element.
    element_codegen_config: Optional[SectionElementDef] = Field(None, description="Codegen for the element")
    # List of element properties that are populated by the module.
    element_properties: Optional[List[ElementPropertyInfo]] = Field(None, description="Element properties")
    # The semantic metadata for the element.
    element_semantic_metadata: Optional[Dict[str, Any]] = Field(None, description="Element semantic metadata")

    # The module settings for the element.
    module_settings: Optional[SectionAndBlockSettings] = Field(None, description="Module settings for the element")

    # The textual context that is passed to the agent for corresponding module.
    element_agent_context: ElementAgentContext = Field(..., description="Agent context for the element")
    
    # The section identifier for the element.
    section_id: str = Field(..., description="Section identifier")


class SectionAgentContext(BaseModel):
    """
    Element-level agent context for autopopulation.
    """
    section_index: int = Field(description="Index of the section on the page")
    section_l0: str = Field(description="Top-level section type (e.g., hero, footer, testimonial)")
    section_l1: str = Field(description="Sub-level section subtype (e.g., banner, grid, list)")
    section_style_description: str = Field(description="Short description of the section styles")
    section_content_description: str = Field(description="Short description of the section content")
    section_content_providers: Optional[List[str]] = Field(
        default=None,
        description="Providers that are used to generate the section content"
    )
    section_media_providers: Optional[List[str]] = Field(
        default=None,
        description="Providers that are used to generate the section media"
    )


class SectionModuleLevelContext(BaseModel):
    """
    Section-level context for autopopulation decisions.
    """
    section_id: str = Field(..., description="Section identifier")
    section_name: str = Field(..., description="Section name")
    
    # The name of the module that is being processed.
    module_name: str = Field(..., description="Module name")

    element_module_level_context: List[ElementModuleLevelContext] = Field(..., description="Element module level context")
    
    # The textual context that is passed to the agent for corresponding module.
    section_agent_context: SectionAgentContext = Field(..., description="Agent context for the section")



class SectionContext(BaseModel):
    """
    Section context for autopopulation.
    """
    # Other agentic module level context for the section.
    section_module_level_context: Dict[str, SectionModuleLevelContext] = Field(..., description="Section module level context")


class TemplateModuleLevelContext(BaseModel):
    """
    Template-level context containing module level information for autopopulation.
    """
    
    # All sections and elements (for global analysis)
    sections: List[SectionModuleLevelContext] = Field(default_factory=list, description="All sections in the template")
    module_name: str = Field(..., description="Module name")
    
    # The textual context that is passed to the agent for corresponding module.
    template_agent_context: str = Field(..., description="Agent context for the template")


class TemplateContext(BaseModel):
    """
    Template context for autopopulation.
    """
    # Other agentic module level context for the template.
    template_module_level_context: Dict[str, TemplateModuleLevelContext] = Field(..., description="Template module level context")

# ============================================================================
# Outputs (Decisions; with module level generated settings.)
# ============================================================================


class ElementModuleLevelOutput(BaseModel):
    """
    Element-level context for autopopulation.
    """
    element_id: str = Field(..., description="Element identifier")
    block_type: Optional[str] = Field(None, description="Block type (button, text, image, etc.)")
    element_type: str = Field(..., description="Element type (button, text, image, etc.)")
    module_name: str = Field(..., description="Module name")

    # A module can either return to me module settings or element semantic metadata.
    module_settings: Optional[SectionAndBlockSettings] = Field(None, description="Module settings for the element generated post autopopulation at section and template level. By this time all the modules that run at element level should have populated their settings.")

    # Metadata associated with the element. For example, semantic name, etc.
    # This directly doesn't populate settings, but is used as metadata to run other populators.
    metadata: Optional[Dict[str, Any]] = Field(None, description="Metadata for the element generated post autopopulation at section and template level. By this time all the modules that run at element level should have populated their metadata.")


class SectionAgentsOutput(BaseModel):
    """
    Output for a single section.
    """
    # All elements in the section.
    module_level_agent_output: Dict[str, List[ElementModuleLevelOutput]] = Field(..., description="Element module level outputs")
    


class TemplateAgentsOutput(BaseModel):
    """
    Template-level outputs (decisions made at template scope).
    """
    # First key is module name, second key is section name, Value is a list to all elements in that section.
    module_section_keyed_output: Dict[str, Dict[str, List[ElementModuleLevelOutput]]] = Field(
        default_factory=dict, 
        description="Per-section outputs keyed by module name, section name"
    )