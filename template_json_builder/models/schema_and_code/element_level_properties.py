from enum import Enum
from typing import Optional, List, Union, Dict
from pydantic import BaseModel, Field
from pydantic.config import ConfigDict

# Base model with configuration to use enum values
class BaseModelWithEnum(BaseModel):
    model_config = ConfigDict(use_enum_values=True)  # Automatically convert Enums to their values


class ElementCategory(Enum):
    """Enum to represent element categories."""
    CORE = "CORE"
    HIGHER_ORDER_ELEMENT = "HIGHER_ORDER_ELEMENT"



class ElementType(Enum):
    """Enum to represent element types."""
    BUTTON = "button"
    CONTAINER = "container"
    OUTER_CONTAINER = "outer_container"
    TAG_CONTAINER = "tag_container"
    ICON = "icon"
    IMAGE = "image"
    LINK = "link"
    PRODUCT = "product"
    TEXT = "text"
    VIDEO = "video"
    STAR = "star"
    SIMPLE_VIDEO_AUTOPLAY_MUTE = "simple_video_autoplay_mute"
    INPUT = "input"
    CHECKBOX = "checkbox"
    DROPDOWN = "dropdown"
    HTML = "html"
    FORM = "form"


class PropertyFieldType(Enum):
    """Enum to represent different property field types."""
    CONTENT = "CONTENT"
    CSS_PROPERTY = "CSS_PROPERTY"
    CSS_PROPERTY_HOVER = "CSS_PROPERTY_HOVER"
    LAYOUT_CONTROL_PROPERTY = "LAYOUT_CONTROL_PROPERTY"
    HTML_ATTRIBUTE = "HTML_ATTRIBUTE"
    SHOPIFY_ATTRIBUTE = "SHOPIFY_ATTRIBUTE"


class PropertyFieldSubType(Enum):
    """Enum to represent different property field types."""
    NA = "NA"
    TEXT_STYLES = "TEXT_STYLES"
    COLOR = "COLOR"
    BORDER_STYLES = "BORDER_STYLES"
    LAYOUT_STYLES = "LAYOUT_STYLES"
    PADDING_AND_MARGIN = "PADDING_AND_MARGIN"
    COLOR_HOVER = "COLOR_HOVER"
    TEXT_STYLES_HOVER = "TEXT_STYLES_HOVER"
    BORDER_STYLES_HOVER = "BORDER_STYLES_HOVER"
    DIMENSION_STYLES = "DIMENSION_STYLES"
    MISC = "MISC"
    SVG = "SVG"
    SVG_IMG = "SVG_IMG"
    SVG_PATH = "SVG_PATH"
    COLOR_PLACEHOLDER = "COLOR_PLACEHOLDER"
    FOCUS_STYLES = "FOCUS_STYLES"
    TEXT_STYLES_LABEL = "TEXT_STYLES_LABEL"
    COLOR_LABEL = "COLOR_LABEL"
    BORDER_STYLES_CONTROL = "BORDER_STYLES_CONTROL"
    COLOR_CONTROL = "COLOR_CONTROL"
    COLOR_CONTROL_CHECKED = "COLOR_CONTROL_CHECKED"


class PropertyValueHelperFieldType(Enum):
    """Enum to represent different property field types."""
    WIDTH = "WIDTH"
    HEIGHT = "HEIGHT"
    MAX_WIDTH = "MAX_WIDTH"
    PADDING_DIM = "PADDING_DIM"
    LETTER_SPACE = "LETTER_SPACE"


class PropertyStyleUnit(Enum):
    """Enum to represent Shopify-compatible field types."""
    DEGREE = "deg"
    PIXEL = "px"
    PERCENT = "%"
    EM = "em"


class ShopifySchemaFieldType(Enum):
    """Enum to represent Shopify-compatible field types."""
    RICHTEXT = "richtext"
    RANGE = "range"
    COLOR = "color"
    SELECT = "select"
    COLOR_BACKGROUND = "color_background"
    CHECKBOX = "checkbox"
    IMAGE_PICKER = "image_picker"
    TEXT = "text"
    URL = "url"
    PRODUCT = "product"
    VIDEO = "video"
    HTML = "html"


class AutopopulationModuleTypes(Enum):
    """Supported autopop modules that can act on an element."""

    # ------------------ Color Inference AI Prompts / Agents ------------------
    # choose wrapper/container background color or gradient. This decision happens at 
    # template level, rest of text colors is conditioned on this.
    CONTAINER_COLOR = "container_color"

    # set text, button and other colors (palette tokens, enforce contrast rules)
    # This is in contrast to the container color, which is chosen at template level.
    ELEMENT_TEXT_COLOR = "element_text_color"

    ELEMENT_BUTTON_COLOR = "element_button_color"

    ELEMENT_MISC_COLOR = "element_misc_color"

    ELEMENT_LINK_COLOR = "element_link_color"

    # Represents color of the input, checkbox, dropdown elements.
    ELEMENT_INPUT_COLOR = "element_input_color"
    # ------------------ Color Inference AI Prompts / Agents ------------------


    # Lets define semantic name module type here as well. While it will not be used for branding,
    # it will be used for semantic name inference.
    SEMANTIC_NAME = "semantic_name"

    # ------------------ Content Population / Agents ------------------
    # generate/transform textual or HTML content (headings, body copy, CTAs)
    CONTENT = "content"
    
    # Specific content types for more granular control
    CONTENT_DEFAULT = "content_default"      # Default content (button, star rating etc)
    CONTENT_TEXT = "content_text"      # Text-based content (headings, body text, CTAs)
    CONTENT_IMAGE = "content_image"    # Image content (product images, hero images, etc.)
    CONTENT_VIDEO = "content_video"    # Video content (product videos, background videos, etc.)
    CONTENT_PRODUCT = "content_product"    # Product content (product images, product videos, etc.)
    CONTENT_HTML = "content_html"          # HTML embed content (maps, YouTube, etc.)
    # ------------------ Content Population / Agents ------------------


    # --------- Semantic Name Inference AI Prompts / Agents + Brand Style Pack ------------------

    # typography & decoration intent (font family, weight, transform, shadows)
    # This comes from element level brand style pack once the element semantic name is inferred
    # with a prompt.
    STYLING_MODULE = "styling_module" 

    # --------- Semantic Name Inference AI Prompts / Agents + Brand Style Pack ------------------ 
    
    # ------------------ Layout Control / Copied from base template ------------------
    # alignment, spacing, display, flex/grid order (notation module)
    LAYOUT_CONTROL = "layout_control"  

    # copy/override font sizes for mobile/desktop (notation module)
    LAYOUT_FONT_SIZE = "layout_font_size"  
    # ------------------ Layout Control / Copied from base template ------------------
    
    
    # ------------------ Other Controls / Non visible / Copied from base template -------
    # accessibility constraints: alt text, heading levels, contrast thresholds
    ADA = "ada"  
    
    # define user flow: CTA destination, redirect vs side-cart, tracking params
    JOURNEY = "journey"

    # perf tweaks: lazyload, media formats, resize bounds, inline css budgets
    PERFORMANCE = "performance"
    # ------------------ Other Controls / Non visible / Copied from base template -------


class ElementPropertyAutopopulationInfo(BaseModelWithEnum):
    """
    Handles autopopulation-related fields and sub-fields.
    """
    property_styling_sub_fields: Optional[List[str]] = Field(
        None, description="List of sub-fields for styling (e.g., border-left-width, border-right-width)."
    )
    module: Optional[AutopopulationModuleTypes] = Field(None, description="Groups properties by functional module.")
    default_value: Optional[str] = Field(
        None, description="Value used for template JSON generation."
    )
    property_value_helper: Optional[PropertyValueHelperFieldType] = Field(None, description="Hints on how to generate random values for this property value.")


class ElementPropertyStylesInfo(BaseModelWithEnum):
    """
    Handles styling-related information for an element property.
    """
    property_field_type: PropertyFieldType = Field(..., description="Categorizes the property (e.g., CONTENT, CSS_PROPERTY).")
    property_field_subtype: PropertyFieldSubType = Field(..., description="Categorizes the css property into sub categories.")
    property_value_unit: Optional[PropertyStyleUnit] = Field(None, description="Measurement unit for CSS properties.")
    must_have: Optional[bool] = Field(
        None, description="Indicates if the property should always exist or be conditionally added."
    )
    differ_across_devices: Optional[bool] = Field(
        None, description="Indicates if the property should differ across devices for responsive design."
    )


class ElementPropertyShopifySchemaInfo(BaseModelWithEnum):
    """
    Captures Shopify schema integration details.
    """
    shopify_schema_field_type: ShopifySchemaFieldType = Field(..., description="Shopify-compatible field type.")
    shopify_schema_field_metadata: Optional[Union[Dict[str, float], List[str]]] = Field(
        None, description="Metadata for the Shopify schema field, either as a range or a list of options."
    )
    default: Optional[str] = Field(None, description="Default value for the property.")
    varies_across_blocks: Optional[bool] = Field(
        None, description="Determines if the property varies across blocks."
    )


class ElementPropertyInfo(BaseModelWithEnum):
    """
    Represents a property of an element, including references to detailed property classes.
    """
    property_field_name: str = Field(..., description="Property name for the given element type.")
    group_name: str = Field(..., description="Logical grouping of related properties.")
    group_position: int = Field(..., description="Position of the property within its group.")
    autopopulation_info: Optional[ElementPropertyAutopopulationInfo] = Field(
        None, description="Autopopulation-related details for the property."
    )
    styles_info: Optional[ElementPropertyStylesInfo] = Field(
        None, description="Styling-related details for the property."
    )
    shopify_schema_info: Optional[ElementPropertyShopifySchemaInfo] = Field(
        None, description="Shopify schema-related details for the property."
    )


class ElementInfo(BaseModelWithEnum):
    """
    Represents core metadata about the element, including its list of properties.
    """
    element_type: ElementType = Field(..., description="Specifies the type of the element.")
    element_category: ElementCategory = Field(..., description="Distinguishes between CORE and higher-order elements.")
    properties: List[ElementPropertyInfo] = Field(..., description="List of properties for the element.")


class ElementCodeGenerationData(BaseModel):
    """
    Data class to encapsulate all information needed for processing an element.
    """
    element_id: str = Field(..., description="Prefix for property field names (e.g., 'heading').")
    element_info: ElementInfo = Field(..., description="Metadata and properties of the element.")
    is_element_inside_block: bool = Field(..., description="Indicates if the element is block-level.")
    block_type: Optional[str] = Field(..., description="The block type inside which property names should be defined.")
    should_css_be_defined_inside_block: bool = Field(
        ..., description="Defines whether CSS open fields are defined in blocks or section settings. This is only relevant for block level elements"
    )
    add_content_open_field: bool = Field(..., description="Indicates if content open field should be added for the given element. Its generally false, where elements are connected with the product object.")
    html_code_label: Optional[str]


class SchemaGenerationResult(BaseModel):
    section_settings: List[Dict]
    block_type_to_block_section_settings: Dict[str, List[Dict]]
    shopify_schema: Dict
    schema_string: str


class CategorizedCSSRules(BaseModel):
    base_properties: List[Dict[str, str]] = []
    desktop_properties: List[Dict[str, str]] = []
    rich_text_font_base: List[Dict[str, str]] = []
    rich_text_font_desktop: List[Dict[str, str]] = []
    base_hover_properties: List[Dict[str, str]] = []
    rich_text_font_hover_properties: List[Dict[str, str]] = []
