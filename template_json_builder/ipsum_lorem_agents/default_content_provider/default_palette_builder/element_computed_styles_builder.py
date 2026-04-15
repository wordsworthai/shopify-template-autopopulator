from typing import Dict, Any, Optional
from dataclasses import dataclass
from template_json_builder.models.autopop_dataclasses.prompt_spec.brand_palette import ButtonVariant, Device, RoleVariants, BrandElementComputedStyle, TextRole, FontColorRole, BrandPalette

from typing import Dict, Any, Optional
import re

# -----------------------------
# small helpers / constants
# -----------------------------
def normalize_hover_keys(d: Dict[str, Any]) -> Dict[str, Any]:
    """Collapse accidental ':hover:hover' -> ':hover'."""
    out = {}
    for k, v in d.items():
        out[re.sub(r'(?:\:hover)+$', ':hover', k)] = v
    return out

NEUTRALS = {
    "white": "#FFFFFF",
    "black": "#000000",
    "gray_50":  "#F9FAFB",
    "gray_100": "#F3F4F6",
    "gray_200": "#E5E7EB",
    "gray_300": "#D1D5DB",
    "gray_400": "#9CA3AF",
    "gray_500": "#6B7280",
    "gray_600": "#4B5563",
    "gray_700": "#374151",
    "gray_800": "#1F2937",
    "gray_900": "#111827",
}

# Whitelists to ensure we only emit what you care about
BUTTON_ALLOWED_BASE_PROPS = [
    "text-decoration", "color", "font-family", "font-weight", "text-transform",
    "font-size", "font-style", "line-height", "letter-spacing",
    "background-color", "border-radius", "border-color", "border-style",
    "border-width", "min-width", "padding-top", "padding-bottom",
    "padding-right", "padding-left", "margin-top", "margin-bottom",
]
BUTTON_HOVERABLE_PROPS = ["background-color", "color", "border-color"]

TEXT_ALLOWED_PROPS = [
    "font-family", "font-weight", "font-size", "text-transform", "color",
    "font-style", "letter-spacing", "line-height", "text-align",
]

# -----------------------------
# BUTTONS (union dict)
# -----------------------------
def _button_typo_defaults() -> Dict[str, str]:
    return {
        "text-decoration": "none",
        "font-family": "system-ui, -apple-system, Segoe UI, Roboto, Ubuntu, Cantarell, Noto Sans, Helvetica Neue, Arial, sans-serif",
        "font-weight": "600",
        "text-transform": "none",
        "font-size": "14px",
        "font-style": "normal",
        "line-height": "20px",
        "letter-spacing": "0",
    }

def _button_box_defaults() -> Dict[str, str]:
    return {
        "border-style": "solid",
        "border-width": "1px",
        "border-radius": "8px",
        "min-width": "120px",
        "padding-top": "10px",
        "padding-bottom": "10px",
        "padding-right": "16px",
        "padding-left": "16px",
        "margin-top": "0px",
        "margin-bottom": "0px",
    }

def build_button_all_computed_styles_union(
    variant: ButtonVariant,
    *,
    overrides: Optional[Dict[str, Dict[str, str]]] = None,  # {'background-color': {'base':'#..','hover':'#..'}, 'font-weight': {'base':'700'}}
    mobile: bool = False,
) -> Dict[str, Any]:
    """
    Emit ONE dict with base + hover keys (raw CSS names).
    Hover keys included only for: background-color:hover, color:hover, border-color:hover.
    """
    # Start with base defaults (only allowed properties)
    base: Dict[str, Any] = {**_button_typo_defaults(), **_button_box_defaults()}

    # Variant defaults (bg/fg/border + hovers)
    if variant == ButtonVariant.LIGHT:
        bg, fg, bd = NEUTRALS["white"], NEUTRALS["gray_900"], NEUTRALS["gray_300"]
        bg_h, fg_h, bd_h = NEUTRALS["gray_50"], fg, NEUTRALS["gray_400"]
    elif variant == ButtonVariant.DARK:
        bg, fg, bd = NEUTRALS["gray_900"], NEUTRALS["white"], NEUTRALS["gray_900"]
        bg_h, fg_h, bd_h = NEUTRALS["gray_800"], fg, NEUTRALS["gray_800"]
    else:  # ButtonVariant.ADD_TO_CART
        bg, fg, bd = NEUTRALS["gray_900"], NEUTRALS["white"], NEUTRALS["gray_900"]
        bg_h, fg_h, bd_h = NEUTRALS["gray_800"], fg, NEUTRALS["gray_800"]

    base["background-color"] = bg
    base["color"] = fg
    base["border-color"] = bd

    # Mobile tweaks (light padding/font adjustments)
    if mobile:
        base.update({
            "font-size": "13px",
            "line-height": "18px",
            "min-width": "104px",
            "padding-right": "14px",
            "padding-left": "14px",
            "padding-top": "9px",
            "padding-bottom": "9px",
        })

    # Apply overrides (accept only whitelisted keys)
    if overrides:
        for prop, vals in overrides.items():
            if prop in BUTTON_ALLOWED_BASE_PROPS:
                if "base" in vals and vals["base"] is not None:
                    base[prop] = vals["base"]
            if prop in BUTTON_HOVERABLE_PROPS:
                if "hover" in vals and vals["hover"] is not None:
                    # We'll add to union as `<prop>:hover` later
                    pass

    # Build union dict
    union: Dict[str, Any] = {}
    # base props
    for prop in BUTTON_ALLOWED_BASE_PROPS:
        if prop in base and base[prop] is not None:
            union[prop] = base[prop]
    # hover props (defaults or overrides)
    hover_defaults = {
        "background-color": bg_h,
        "color": fg_h,
        "border-color": bd_h,
    }
    for prop in BUTTON_HOVERABLE_PROPS:
        hov_val = hover_defaults[prop]
        if overrides and prop in overrides and overrides[prop].get("hover") is not None:
            hov_val = overrides[prop]["hover"]
        union[f"{prop}:hover"] = hov_val

    return normalize_hover_keys(union)

def make_default_button_exemplar(
    variant: ButtonVariant,
    *,
    base_url: str = "about:base-palette",
    device: Device = None,
    overrides: Optional[Dict[str, Dict[str, str]]] = None,
) -> BrandElementComputedStyle:
    """Wrap the union dict into your BrandElementComputedStyle model."""
    if device is None:
        device = Device.DESKTOP
    all_cs = build_button_all_computed_styles_union(
        variant,
        overrides=overrides,
        mobile=(device == Device.MOBILE),
    )
    label = "Add to cart" if variant == ButtonVariant.ADD_TO_CART else "Button"
    return BrandElementComputedStyle(
        base_url=base_url,
        device=device,
        element=f'<button type="button">{label}</button>',
        element_text_content=label,
        screenshot_s3_url=None,
        all_computed_styles=all_cs,
        elp_computed_styles={},
        font_lookup_key=None,
    )

def make_default_button_variants(
    variant: ButtonVariant,
    *,
    base_url: str = "about:base-palette",
) -> RoleVariants:
    desktop = make_default_button_exemplar(variant, base_url=base_url, device=Device.DESKTOP)
    mobile  = make_default_button_exemplar(variant, base_url=base_url, device=Device.MOBILE)
    return RoleVariants(desktop=desktop, mobile=mobile)

# -----------------------------
# TEXT (union dict; no hover)
# -----------------------------
def _text_typography_defaults(role: TextRole, mobile: bool) -> Dict[str, str]:
    # desktop baselines
    sizes = {
        TextRole.MAIN_HEADING:        ("36px","44px","700"),
        TextRole.SECTION_HEADING:     ("28px","34px","700"),
        TextRole.SUBHEADING:          ("20px","28px","600"),
        TextRole.BODY_TEXT:           ("16px","24px","400"),
        TextRole.AUX_TEXT:            ("13px","18px","400"),
        TextRole.PRODUCT_TITLE:       ("20px","28px","600"),
        TextRole.PRODUCT_PRICE:       ("18px","24px","700"),
        TextRole.PRODUCT_PRICE_COMPARE:("16px","24px","400"),
        TextRole.PRODUCT_REVIEW:      ("14px","20px","400"),
    }
    fs, lh, fw = sizes.get(role, ("16px","24px","400"))
    if mobile:
        mobile_map = {
            TextRole.MAIN_HEADING: ("28px","34px"),
            TextRole.SECTION_HEADING: ("22px","28px"),
            TextRole.SUBHEADING: ("18px","24px"),
            TextRole.BODY_TEXT: ("15px","22px"),
            TextRole.AUX_TEXT: ("12px","16px"),
            TextRole.PRODUCT_TITLE: ("18px","26px"),
            TextRole.PRODUCT_PRICE: ("16px","22px"),
            TextRole.PRODUCT_PRICE_COMPARE: ("15px","22px"),
            TextRole.PRODUCT_REVIEW: ("13px","18px"),
        }
        if role in mobile_map:
            fs, lh = mobile_map[role]
    return {
        "font-family": "system-ui, -apple-system, Segoe UI, Roboto, Ubuntu, Cantarell, Noto Sans, Helvetica Neue, Arial, sans-serif",
        "font-weight": fw,
        "font-size": fs,
        "text-transform": "none",
        "color": NEUTRALS["gray_800"],  # may be overridden by palette below
        "font-style": "normal",
        "letter-spacing": "0",
        "line-height": lh,
        "text-align": "left",
    }

def _palette_color_for_text_role(role: TextRole, palette: Optional[BrandPalette]) -> str:
    if palette:
        dom1 = palette.dominant.get(FontColorRole.DOMINANT_1)
        dom2 = palette.dominant.get(FontColorRole.DOMINANT_2)
        acc  = palette.dominant.get(FontColorRole.ACCENT)
    else:
        dom1 = dom2 = acc = None
    if role in (TextRole.MAIN_HEADING, TextRole.SECTION_HEADING, TextRole.PRODUCT_TITLE):
        return (dom1.base if (dom1 and dom1.base) else NEUTRALS["gray_900"])
    if role in (TextRole.SUBHEADING, TextRole.AUX_TEXT, TextRole.BODY_TEXT, TextRole.PRODUCT_REVIEW, TextRole.PRODUCT_PRICE_COMPARE):
        return (dom2.base if (dom2 and dom2.base) else NEUTRALS["gray_700"])
    if role is TextRole.PRODUCT_PRICE:
        return (acc.base if (acc and acc.base) else NEUTRALS["gray_900"])
    return NEUTRALS["gray_800"]


def build_text_all_computed_styles_union(
    role: TextRole,
    palette: Optional[BrandPalette],
    *,
    overrides: Optional[Dict[str, str]] = None,  # {'font-weight': '500', 'text-align': 'center', ...}
    mobile: bool = False,
) -> Dict[str, Any]:
    """
    Emit ONE dict with only the requested text properties (no hover).
    """
    base = _text_typography_defaults(role, mobile)
    base["color"] = _palette_color_for_text_role(role, palette)
    if overrides:
        for prop, value in overrides.items():
            if prop in TEXT_ALLOWED_PROPS and value is not None:
                base[prop] = value
    # keep only whitelisted keys
    union = {k: v for k, v in base.items() if k in TEXT_ALLOWED_PROPS and v is not None}
    return union


def make_default_text_exemplar(
    role: TextRole,
    palette: Optional[BrandPalette],
    *,
    base_url: str = "about:base-palette",
    device: Device = None,
    overrides: Optional[Dict[str, str]] = None,
) -> BrandElementComputedStyle:
    if device is None:
        device = Device.DESKTOP
    all_cs = build_text_all_computed_styles_union(
        role, palette, overrides=overrides, mobile=(device == Device.MOBILE)
    )
    tag_map = {
        TextRole.MAIN_HEADING: "h1",
        TextRole.SECTION_HEADING: "h2",
        TextRole.SUBHEADING: "h3",
        TextRole.BODY_TEXT: "p",
        TextRole.AUX_TEXT: "span",
        TextRole.PRODUCT_TITLE: "h3",
        TextRole.PRODUCT_PRICE: "span",
        TextRole.PRODUCT_PRICE_COMPARE: "span",
        TextRole.PRODUCT_REVIEW: "span",
    }
    tag = tag_map.get(role, "span")
    sample = role.value.replace("_", " ").title()
    return BrandElementComputedStyle(
        base_url=base_url,
        device=device,
        element=f"<{tag}>{sample}</{tag}>",
        element_text_content=sample,
        screenshot_s3_url=None,
        all_computed_styles=all_cs,
        elp_computed_styles={},
        font_lookup_key=None,
    )


def make_default_text_variants(
    role: TextRole,
    palette: Optional[BrandPalette],
    *,
    base_url: str = "about:base-palette",
) -> "RoleVariants":
    desktop = make_default_text_exemplar(role, palette, base_url=base_url, device=Device.DESKTOP)
    mobile  = make_default_text_exemplar(role, palette, base_url=base_url, device=Device.MOBILE)
    return RoleVariants(desktop=desktop, mobile=mobile)
