from typing import Any, List, Dict
from pydantic import BaseModel, Field
from enum import Enum

# ==================== Common Media Element Autopop Dataclasses Start ====================

class Device(str, Enum):
    MOBILE = "MOBILE"
    DESKTOP = "DESKTOP"


class MediaDeviceSpecificMetadata(BaseModel):
    width: int
    height: int
    source: str


class ShopifyImageObject(BaseModel):
    alt: str
    aspect_ratio: float
    height: int
    id: str
    src: str
    width: int
    # This can be relevant for preview image used inside a video.
    url: str


class ShopifyVideoSource(BaseModel):
    format: str
    height: int
    mime_type: str
    url: str
    width: int


class ShopifyVideoObject(BaseModel):
    filename: str
    alt: str
    aspect_ratio: float
    id: str
    preview_image: ShopifyImageObject
    sources: List[ShopifyVideoSource]


class SectionMediaElementAutopopInputEntry(BaseModel):
    # Unique identifer for the section.
    section_index: int = Field(description="Index of the section on the page")

    # Section metadata, comes from section metadata provider.
    section_l0: str = Field(description="Top-level section type (e.g., hero, footer, testimonial)")
    section_l1: str = Field(description="Sub-level section subtype (e.g., banner, grid, list)")
    media_provider_list: List[str] = Field(description="the list of media providers that are used to generate the media")

    # Unique identifer for the element inside section, comes from dev task id on server.
    element_id: str = Field(description = "element id of the media element")
    block_type: str = Field(description = "unique identifier for the block it belongs to incase repeating")
    block_index: int = Field(description="the index of the block the element belongs to")

    media_metadata: Dict[Device, MediaDeviceSpecificMetadata] = Field(description="the metadata of the media, helpful for generating recommendation.")

# ==================== Common Media Element Autopop Dataclasses End ====================

# ==================== Image Autopop Dataclasses Start ====================

class SectionImageElementAutopopInputModel(BaseModel):
    # the url of the brand.
    brand_url: str = Field(description="the url of the brand")

    # The url of entity for which we are calling population
    entity_url: str = Field(description="the url of the entity")

    images: List[SectionMediaElementAutopopInputEntry]

    # The response from tool calling in previous node
    data_context: Dict[str, Any]


# ---------------- Output Models ----------------
class SectionImageElementAutopopOutputEntry(BaseModel):
    """Maps a specific element in a section to the output image."""
    # Unique identifer for the section.
    section_index: int = Field(description="The id of the section on the page")

    element_id: str = Field(description = "element id of the image element.") 
    block_type: str = Field(description = "unique identifier for the block it belongs to incase repeating, wwai_base_settings if not repeating")
    block_index: int = Field(description="the index of the block the element belongs to")

    image: ShopifyImageObject = Field(description="the recommended image for the section")


class SectionImageElementAutopopOutputModel(BaseModel):
    """Collection of section elements mapped to their images."""
    mappings: List[SectionImageElementAutopopOutputEntry]

# ==================== Image Autopop Dataclasses End ====================

# ==================== Video Autopop Dataclasses Start ====================

class SectionVideoElementAutopopInputModel(BaseModel):
    # the url of the brand.
    brand_url: str = Field(description="the url of the brand")

    # The url of entity for which we are calling population
    entity_url: str = Field(description="the url of the entity")

    videos: List[SectionMediaElementAutopopInputEntry]

    # The response from tool calling in previous node
    data_context: Dict[str, Any]


# ---------------- Output Models ----------------
class SectionVideoElementAutopopOutputEntry(BaseModel):
    """Maps a specific element in a section to the output video."""
    # Unique identifer for the section.
    section_index: int = Field(description="The index of the section on the page")

    element_id: str = Field(description = "element id of the video element") 
    block_type: str = Field(description = "unique identifier for the block it belongs to incase repeating, wwai_base_settings if not repeating")
    block_index: int = Field(description="the index of the block the element belongs to")

    video: ShopifyVideoObject = Field(description="the recommended video for the element in the section")


class SectionVideoElementAutopopOutputModel(BaseModel):
    """Collection of section elements mapped to their videos."""
    mappings: List[SectionVideoElementAutopopOutputEntry]

# ==================== Video Autopop Dataclasses End ====================