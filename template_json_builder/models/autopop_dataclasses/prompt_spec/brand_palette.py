from enum import Enum
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List
from pydantic.config import ConfigDict
from typing import Optional


class WWAIBase(BaseModel):
    model_config = ConfigDict(use_enum_values=True)


class TextRole(str, Enum):
    MAIN_HEADING = "main_heading"
    SECTION_HEADING = "section_heading"
    SUBHEADING = "subheading"
    BODY_TEXT = "body_text"
    AUX_TEXT = "auxillary_text"
    PRODUCT_TITLE = "product_title"
    PRODUCT_PRICE = "product_price"
    PRODUCT_REVIEW = "product_review"
    PRODUCT_PRICE_COMPARE = "product_price_compare"


class ButtonVariant(str, Enum):
    LIGHT = "light"
    DARK = "dark"
    ADD_TO_CART = "add to cart"


class AuxColorRole(str, Enum):
    STAR_COLOR_1 = "star_color_1"
    STAR_COLOR_2 = "star_color_2"
    SPECIAL_1 = "special_element_color_1"
    SPECIAL_2 = "special_element_color_2"
    MEDIA_BORDER = "media_border_color"


class FontColorRole(str, Enum):
    DOMINANT_1 = "dominant_color_1"
    DOMINANT_2 = "dominant_color_2"
    ACCENT = "accent"


class BackgroundColorRole(str, Enum):
    DOMINANT_1 = "bg_dominant_1"
    DOMINANT_2 = "bg_dominant_2"
    ACCENT = "bg_accent_1"


class Device(str, Enum):
    DESKTOP = "desktop"
    MOBILE = "mobile"


def to_text_role(element_sub_type: Optional[str]) -> Optional[TextRole]:
    if not element_sub_type:
        return None
    try:
        return TextRole(element_sub_type)  # works because Enum values = API strings
    except ValueError:
        return None


def to_button_role(element_sub_type: Optional[str]) -> Optional[ButtonVariant]:
    if not element_sub_type:
        return None
    try:
        return ButtonVariant(element_sub_type)  # works because Enum values = API strings
    except ValueError:
        return None


class BrandFont(WWAIBase):
    # Canonical lookup key f"{family}|{weight_str}|{style}" from actual fonts in brand website
    font_lookup_key: str
    
    # Canonical lookup key f"{family}|{weight_str}|{style}" from readable fonts used.
    readable_font_lookup_key: str

    # The brand url for which we have this font.
    brand_url: str
    # if this font was observed tied to a text role or a button role (main_heading, body_text, etc.)
    button_role: Optional[ButtonVariant] = None
    text_role: Optional[TextRole] = None

    # Human sourced font family, weight and styles, these come from google sheets.
    readable_font_family: str
    readable_font_weight: str
    readable_font_style: str

    # Family info, as present in brands output coming from palette / chrome extension.
    font_family: str
    fallback_font_family: Optional[str] = None
    font_weight: str      # "400", "700"
    font_style: str       # "normal", "italic"

    
    # Available font files by format
    font_files: Dict[str, str] = Field(
        default_factory=dict,
        description="Mapping of format → file URL, e.g. {'ttf':'s3://...','woff':'s3://...','woff2':'s3://...'}"
    )


class BrandElementComputedStyle(WWAIBase):
    # The base page url from which this element was extracted.
    base_url: str
    # The device from which this element was extracted.
    device: Device
    # The element html content as scraped from the brand website.
    element: str
    # The element text content as scraped from the brand website.
    element_text_content: Optional[str] = None
    # The screenshot of the element taken from the brand website.
    screenshot_s3_url: Optional[str] = None

    # The computed styles of the element.
    all_computed_styles: Dict[str, Any]
    # A filtered and mapped version of computed styles, compatible with WWAI ELP.
    elp_computed_styles: Dict[str, Any] = Field(default_factory=dict)

    # normalized font info (makes joining easier)
    font_lookup_key: Optional[str] = None


class ColorVariant(WWAIBase):
    base: Optional[str] = None
    hover: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Optional metadata about this color")


class BrandPalette(WWAIBase):
    dominant: Dict[FontColorRole, ColorVariant] = Field(default_factory=dict)
    aux: Dict[AuxColorRole, ColorVariant] = Field(default_factory=dict)
    background_colors: Dict[BackgroundColorRole, ColorVariant] = Field(default_factory=dict)


class RoleVariants(WWAIBase):
    desktop: Optional[BrandElementComputedStyle] = None
    mobile: Optional[BrandElementComputedStyle] = None


class BrandStylePack(WWAIBase):
    text: Dict[TextRole, RoleVariants] = Field(default_factory=dict)
    button: Dict[ButtonVariant, RoleVariants] = Field(default_factory=dict)
    palette: BrandPalette = Field(default_factory=BrandPalette)
    # new: list of available fonts for this brand
    fonts: Dict[str, BrandFont] = Field(default_factory=dict)  # keyed by font_lookup_key

    brand_url: Optional[str] = None
    version: str = "v1"


# ==================== Agent Related Brand Palette Dataclasses Start ====================
class PaletteTypeEnum(str, Enum):
    BACKGROUND_COLORS = "BACKGROUND_COLORS"
    TEXT_COLORS = "TEXT_COLORS"
    BUTTON_COLORS = "BUTTON_COLORS"
    ICON_COLORS = "ICON_COLORS"
    STAR_COLORS = "STAR_COLORS"
    BORDER_COLORS = "BORDER_COLORS"


class PaletteColorChoices(BaseModel):
    label: str
    color: str


class ColorPalette(BaseModel):
    color_palette: List[PaletteColorChoices]
    

class ColorPaletteInputModel(BaseModel):
    color_palette_type_mapping: Dict[PaletteTypeEnum, ColorPalette]

# ==================== Agent Related Brand Palette Dataclasses End ====================