from typing import List, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum
from template_json_builder.models.autopop_dataclasses.prompt_spec.brand_palette import TextRole, ButtonVariant, AuxColorRole, FontColorRole, ColorPaletteInputModel


class ModuleElement(BaseModel):
    element_id: str = Field(description = "element id of the element")
    block_type: str = Field(description = "unique identifier for the block it belongs to incase repeating")  
    block_index: int = Field(description= "the index of the block the element belongs to")
    element_type: str = Field(description = "type of the element")

    parent_element_id: str = Field(description= "element id of the parent element, is N/A for outer_containers")
    parent_element_block_type: str = Field(description = "unique identifier for the block it belongs to incase repeating")


class ModuleElementWithOutput(BaseModel):
    element: ModuleElement
    # Stores the output at element level, so this can act as module level override for this element.
    output: Dict[str, Any]


# ==================== Background Color Autopop Dataclasses Start ====================

# ---------------- Input Models ----------------
class BackgroundColorAutopopSectionInformationEntry(BaseModel):
    """Dummy Example: {'section_index': 1, 'L0': 'hero', 'L1': 'banner', 'description': 'Hero banner with CTA'}"""
    # Unique identifer for the section.
    section_id : str= Field(description = "unique identifier for a section")
    section_index: int = Field(description="Index of the section on the page")
    
    # Section metadata, comes from section metadata provider.
    section_l0: str = Field(description="Top-level section type (e.g., hero, footer, testimonial)")
    section_l1: str = Field(description="Sub-level section subtype (e.g., banner, grid, list)")
    section_style_description: str = Field(description="Short description of the section content")

    # Unique identifer for the element inside section, comes from dev task id on server.
    element_id: str = Field(description = "element id of the container, can only be entries where element_type is outer container or container")
    block_type: str = Field(description = "unique identifier for the block it belongs to incase repeating")  
    
    # Unique identifer for the parent of the given element, comes from layout parent metadata provider.
    parent_element_id: str = Field(description= "element id of the parent element, is N/A for outer_containers")
    parent_element_block_type: str


class BackgroundColorAutopopInputModel(BaseModel):
    brand_palette: ColorPaletteInputModel
    section_information: List[BackgroundColorAutopopSectionInformationEntry]

# ---------------- Output Models ----------------
class BackgroundColorAutopopSectionBackgroundColor(BaseModel):
    """Maps a section index to a background color hex value."""
    # Unique identifer for the section.
    section_id: str = Field(description="The id of the section on the page")

    element_id: str = Field(description = "element id of the container") 
    block_type: str = Field(description = "unique identifier for the block it belongs to incase repeating, wwai_base_settings if not repeating")

    # Returns the actual color hex from the palette.
    background_color_hex: str = Field(description="The hex code of the background color for this section")


class BackgroundColorAutopopOutputModel(BaseModel):
    """Collection of section indices mapped to their background color hex values."""
    mappings: List[BackgroundColorAutopopSectionBackgroundColor]

# ==================== Background Color Autopop Dataclasses End ====================

# ==================== Common dataclass for color inference ====================

class BackgroundConditionedColorAutopopSectionInformationEntry(BaseModel):
    """Dummy Example: {'section_index': 1, 'value': '#F1F1F1'}"""
    section_index: int = Field(description="Section index of the container/outer_container")
    
    # element id of the background container that contains the section.
    background_container_element_id : str = Field(description= "element id of the container/outer_container which contains the element like button, text , star, icon, etc.")
    background_container_block_type: str = Field(description = "unique identifier for the block it belongs to incase repeating, wwai_base_settings if not repeating")

    background_container_color_hex: str = Field(description="Background color hex code of the section")



# ==================== Background Conditioned Button Color Autopop Dataclasses Start ====================

class BackgroundConditionedButtonColorAutopopSectionInputModel(BaseModel):
    possible_button_colors: ColorPaletteInputModel
    button_background_containers: List[BackgroundConditionedColorAutopopSectionInformationEntry]
    # All of the elements contained inside a given section.
    section_elements: Dict[str, List[ModuleElement]]


# ---------------- Output Models ----------------
class BackgroundConditionedButtonColorOutput(BaseModel):
    """Singular button entry."""
    section_index: int = Field(description="Section index of the placeholder button")
    background_container_element_id: str = Field(description= "element id of the background container where the element is placed.")
    background_container_block_type: str = Field(description = "unique identifier for the block container belongs to incase repeating, wwai_base_settings if not repeating")

    button_color_type: ButtonVariant = Field(description="Button type that renders on this background container - light or dark")


class BackgroundConditionedButtonColorOutputModel(BaseModel):
    """All button entries."""
    buttons: List[BackgroundConditionedButtonColorOutput]
    # An override at section level, which if set, takes precedence over above section level output.
    section_elements_override: Dict[str, List[ModuleElementWithOutput]]

# ==================== Background Conditioned Button Color Autopop Dataclasses End ====================


# ==================== Background Conditioned Text Color Autopop Dataclasses Start ====================

class BackgroundConditionedTextColorAutopopSectionInputModel(BaseModel):
    possible_text_colors: ColorPaletteInputModel
    text_background_containers: List[BackgroundConditionedColorAutopopSectionInformationEntry]
    section_elements: Dict[str, List[ModuleElement]]

# ---------------- Output Models ----------------
class BackgroundConditionedTextColorOutput(BaseModel):
    """Singular button entry."""
    section_index: int = Field(description="Section index of the placeholder button")
    background_container_element_id: str = Field(description= "element id of the background container where the element is placed.")
    background_container_block_type: str = Field(description = "unique identifier for the block container belongs to incase repeating, wwai_base_settings if not repeating")

    text_color_type: FontColorRole = Field(description="Type of the colour of the text in the given container, to be picked from the options in text color sheet ")


class BackgroundConditionedTextColorOutputModel(BaseModel):
    """All text entries."""
    texts: List[BackgroundConditionedTextColorOutput]
    # An override at section level, which if set, takes precedence over above section level output.
    section_elements_override: Dict[str, List[ModuleElementWithOutput]]


class BackgroundConditionedInputColorOutputModel(BaseModel):
    """All input entries (input, checkbox, dropdown). Same structure as text."""
    inputs: List[BackgroundConditionedTextColorOutput]
    section_elements_override: Dict[str, List[ModuleElementWithOutput]] = Field(default_factory=dict)

# ==================== Background Conditioned Text Color Autopop Dataclasses End ====================

# ==================== Background Conditioned Misc Element Autopop Dataclasses Start ====================

class BackgroundConditionedMiscElementAutopopSectionInputModel(BaseModel):
    misc_color_sheet: ColorPaletteInputModel
    misc_element_background_containers: List[BackgroundConditionedColorAutopopSectionInformationEntry]
    section_elements: Dict[str, List[ModuleElement]]

# ---------------- Output Models ----------------
class BackgroundConditionedMiscElementOutput(BaseModel):
    """Singular button entry."""
    section_index: int = Field(description="Section index of the placeholder button")
    background_container_element_id: str = Field(description= "element id of the background container where the element is placed.")
    background_container_block_type: str = Field(description = "unique identifier for the block container belongs to incase repeating, wwai_base_settings if not repeating")

    star_color_type: AuxColorRole = Field(description="type of the star color for this container")
    icon_color_type: AuxColorRole = Field(description= "type of the icon color for this container")
    media_border_color_type: AuxColorRole = Field(description= "type of the media border color for this container")


class BackgroundConditionedMiscElementOutputModel(BaseModel):
    """All misc element entries."""
    misc_elements: List[BackgroundConditionedMiscElementOutput]
    # An override at section level, which if set, takes precedence over above section level output.
    section_elements_override: Dict[str, List[ModuleElementWithOutput]]


# ==================== Background Conditioned Misc Element Autopop Dataclasses End ====================


# ==================== Semantic Name Inference Dataclasses Start ====================

# ---------------- Input Models ----------------
class SectionElementSemanticNameInferenceInfo(BaseModel):
    section_id: str = Field(description="Unique identifier for the section.")
    section_index: int = Field(description="Index of the section in the page.")
    section_l0: str = Field(description="High-level type/category of the section.")
    section_l1: str = Field(description="Sub-type/category of the section.")
    reference_font_size: int = Field(description="Reference font size of the element in base template.")
    element_id: str = Field(description="Identifier for the specific element inside the section.")
    block_type: str= Field(description= "Unique identifier for the block the element belongs to.")


class SemanticNameMappingEntry(BaseModel):
    semantic_name: str = Field(description="Canonical semantic name")
    description: str = Field(description="Description of the semantic name and when to use it")


class SectionElementSemanticNameInferenceInputModel(BaseModel):
    section_info: List[SectionElementSemanticNameInferenceInfo]
    semantic_mapping: List[SemanticNameMappingEntry]

# ---------------- Output Models ----------------
class SectionElementSemanticNameInferenceMapping(BaseModel):
    """Maps each section/element to a semantic name."""
    section_id: str = Field(description="Unique identifier for the section")
    element_id: str = Field(description="Identifier of the element in the section")
    block_type: str= Field(description= "unique identifier for the block the element belongs to")

    # Semantic name of color is already picked from the color inference.
    semantic_name: TextRole = Field(description="The mapped semantic name")


class SectionElementSemanticNameInferenceOutputModel(BaseModel):
    """Collection of section-to-semantic mappings."""
    mappings: List[SectionElementSemanticNameInferenceMapping]

# ==================== Semantic Name Inference Dataclasses End ====================

# ---------------- Input Models ----------------

class ContentAgentSectionInformationEntry(BaseModel):
    section_index: int = Field(description="Index of the section on the page")
    section_id : str= Field(description = "unique identifier for a section")
    section_l0: str = Field(description="Top-level section type (e.g., hero, footer, testimonial)")
    section_l1: str = Field(description="Sub-level section subtype (e.g., banner, grid, list)")


class ContentAgentElementInfoEntry(BaseModel):
    element_id: str = Field(description = "element id of the text")
    block_type: str = Field(description = "unique identifier for the block it belongs to incase repeating")  
    block_index: int = Field(description= "the index of the block the element belongs to")  
    max_word_count: int = Field(description= "maximum number of words for that element")


class ContentAgentInputModel(BaseModel):
    section_info: ContentAgentSectionInformationEntry
    section_content_description: str = Field(description="Short description of the section content")
    element_info: List[ContentAgentElementInfoEntry]
    data_context : str


# ---------------- Output Models ----------------
class ContentAgentTextEntry(BaseModel):
    """A singular text entry mapping between element id and the text"""
    element_id: str = Field(description = "element id of the text")
    block_type: str = Field(description = "unique identifier for the block it belongs to incase repeating")  
    block_index: int = Field(description= "the index of the block the element belongs to")     
    text : str = Field(description= "the text corresponding to the element id")


class ContentAgentOutputModel(BaseModel):
    """Collection of all element id and text mapping for a section"""
    mappings: List[ContentAgentTextEntry]


# ==================== HTML Content Agent Dataclasses Start ====================

class ContentAgentHtmlElementEntry(BaseModel):
    element_id: str = Field(description="element id of the HTML embed")
    block_type: str = Field(description="unique identifier for the block it belongs to incase repeating")
    block_index: int = Field(description="index of the block, -1 for section-level")


class ContentAgentHtmlInputModel(BaseModel):
    section_info: ContentAgentSectionInformationEntry
    element_info: List[ContentAgentHtmlElementEntry]


class ContentAgentHtmlEntry(BaseModel):
    element_id: str = Field(description="element id of the HTML embed")
    block_type: str = Field(description="unique identifier for the block it belongs to incase repeating")
    block_index: int = Field(description="index of the block, -1 for section-level")
    embed_html: str = Field(description="full HTML embed code (e.g. iframe for maps, YouTube)")


class ContentAgentHtmlOutputModel(BaseModel):
    """Collection of element id to embed_html mapping for a section"""
    mappings: List[ContentAgentHtmlEntry]


# ==================== HTML Content Agent Dataclasses End ====================

# ==================== Product Agent Dataclasses Start ====================
class ProductAgentSectionInformationEntry(BaseModel):
    section_index: int = Field(description="Index of the section on the page")
    section_id : str= Field(description = "unique identifier for a section")
    section_l0: str = Field(description="Top-level section type (e.g., hero, footer, testimonial)")
    section_l1: str = Field(description="Sub-level section subtype (e.g., banner, grid, list)")


class ProductAgentElementInfoEntry(BaseModel):
    element_id: str = Field(description = "element id of the text")
    block_type: str = Field(description = "unique identifier for the block it belongs to incase repeating")  
    block_index: int = Field(description= "the index of the block the element belongs to")  


class ProductAgentInputModel(BaseModel):
    section_info: ProductAgentSectionInformationEntry
    section_content_description: str = Field(description="Short description of the section content")
    element_info: List[ProductAgentElementInfoEntry]
    data_context: Dict[str, Any]


# ---------------- Output Models ----------------
class ProductAgentOutputEntry(BaseModel):
    """A singular text entry mapping between element id and the text"""
    element_id: str = Field(description = "element id of the text")
    block_type: str = Field(description = "unique identifier for the block it belongs to incase repeating")  
    block_index: int = Field(description= "the index of the block the element belongs to")     
    product_json : Dict[str, Any] = Field(description= "the product json corresponding to the element id")


class ProductAgentOutputModel(BaseModel):
    """Collection of all element id and text mapping for a section"""
    mappings: List[ProductAgentOutputEntry]

# ==================== Product Agent Dataclasses End ====================