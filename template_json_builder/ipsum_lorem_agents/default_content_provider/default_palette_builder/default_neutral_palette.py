from typing import Dict, Any, Optional, Tuple
from uuid import uuid4
import re
from template_json_builder.models.autopop_dataclasses.prompt_spec.brand_palette import ButtonVariant, TextRole, Device, BrandPalette, FontColorRole, AuxColorRole, BackgroundColorRole, ColorVariant, RoleVariants, BrandStylePack, BrandFont
from template_json_builder.ipsum_lorem_agents.default_content_provider.default_palette_builder.element_computed_styles_builder import make_default_button_exemplar, make_default_text_exemplar
from template_json_builder.ipsum_lorem_agents.default_content_provider.default_palette_builder.html_preview import (
    _split_hover, _dict_to_css, _inject_class, _card
)
from template_json_builder.ipsum_lorem_agents.default_content_provider.default_palette_builder.palette_map_utils.color_palette_utils import palette_to_element_tokens
from template_json_builder.ipsum_lorem_agents.default_content_provider.default_palette_builder.palette_map_utils.font_utils import font_to_element_tokens_and_manifest


# ---- neutral base palette ----------------------------------------------------
def build_neutral_base_brand_palette() -> BrandPalette:
    NEUTRALS = {
        "white": "#FFFFFF",
        "black": "#000000",
        "gray_50":  "#F9FAFB",
        "gray_200": "#E5E7EB",
        "gray_300": "#D1D5DB",
        "gray_600": "#4B5563",
        "gray_700": "#374151",
        "gray_800": "#1F2937",
        "gray_900": "#111827",
    }
    return BrandPalette(
        dominant={
            # keep two darks for light backgrounds
            FontColorRole.DOMINANT_1: ColorVariant(base=NEUTRALS["gray_900"]),
            FontColorRole.DOMINANT_2: ColorVariant(base=NEUTRALS["gray_700"]),
            # single light that will be picked on dark backgrounds
            FontColorRole.ACCENT:     ColorVariant(base=NEUTRALS["gray_50"]),
        },
        aux={
            AuxColorRole.MEDIA_BORDER: ColorVariant(base=NEUTRALS["gray_200"]),
            AuxColorRole.STAR_COLOR_1: ColorVariant(base=NEUTRALS["gray_300"]),
            AuxColorRole.STAR_COLOR_2: ColorVariant(base=NEUTRALS["gray_600"]),
            AuxColorRole.SPECIAL_1: ColorVariant(base=NEUTRALS["gray_300"]),
            AuxColorRole.SPECIAL_2: ColorVariant(base=NEUTRALS["gray_600"]),
        },
        background_colors={
            BackgroundColorRole.DOMINANT_1: ColorVariant(base=NEUTRALS["white"]),
            BackgroundColorRole.DOMINANT_2: ColorVariant(base=NEUTRALS["gray_50"]),
            BackgroundColorRole.ACCENT:     ColorVariant(base=NEUTRALS["gray_900"]),
        },
    )

# ---- assemble BrandStylePack -------------------------------------------------
def build_base_brand_style_pack(
    *,
    palette: Optional[BrandPalette] = None,
    include_mobile: bool = True,
    button_overrides: Optional[Dict[ButtonVariant, Dict[str, Dict[str, str]]]] = None,
    text_overrides: Optional[Dict[TextRole, Dict[str, str]]] = None,
    fonts: Optional[Dict[str, BrandFont]] = None,
) -> BrandStylePack:
    """
    Creates a BrandStylePack with neutral defaults:
      - palette: neutral-only base (or use provided)
      - text: RoleVariants for every TextRole (desktop [+ mobile])
      - button: RoleVariants for LIGHT/DARK/ADD_TO_CART (desktop [+ mobile])
    `button_overrides`: e.g. {ButtonVariant.ADD_TO_CART: {'background-color': {'base':'#2E5BFF','hover':'#2347CC'}}}
    `text_overrides`:   e.g. {TextRole.MAIN_HEADING: {'text-align': 'center'}}
    """
    pal = palette or build_neutral_base_brand_palette()

    # Text role variants
    text_variants: Dict[TextRole, RoleVariants] = {}
    for role in TextRole:
        desktop = make_default_text_exemplar(
            role, pal, device=Device.DESKTOP, overrides=(text_overrides or {}).get(role)
        )
        mobile = make_default_text_exemplar(
            role, pal, device=Device.MOBILE, overrides=(text_overrides or {}).get(role)
        ) if include_mobile else None
        text_variants[role] = RoleVariants(desktop=desktop, mobile=mobile)

    # Button role variants
    button_variants: Dict[ButtonVariant, RoleVariants] = {}
    for variant in ButtonVariant:
        desktop = make_default_button_exemplar(
            variant, device=Device.DESKTOP, overrides=(button_overrides or {}).get(variant)
        )
        mobile = make_default_button_exemplar(
            variant, device=Device.MOBILE, overrides=(button_overrides or {}).get(variant)
        ) if include_mobile else None
        button_variants[variant] = RoleVariants(desktop=desktop, mobile=mobile)

    return BrandStylePack(
        text=text_variants,
        button=button_variants,
        palette=pal,
        fonts=fonts or {},   # Use provided fonts or empty dict
        version="v1",
    )

# ---- convert tokens to BrandPalette and overrides -------------------------

def _tokens_to_brand_palette(color_tokens: Dict[Tuple[str, str, str], str]) -> BrandPalette:
    """
    Converts color tokens dictionary to BrandPalette.
    
    Token format: (element, key, key_type) -> color_value
    """
    dominant: Dict[FontColorRole, ColorVariant] = {}
    aux: Dict[AuxColorRole, ColorVariant] = {}
    background_colors: Dict[BackgroundColorRole, ColorVariant] = {}
    
    # Map text colors to FontColorRole
    if ("text", "dominant_color_1", "text_color") in color_tokens:
        dominant[FontColorRole.DOMINANT_1] = ColorVariant(
            base=color_tokens[("text", "dominant_color_1", "text_color")]
        )
    if ("text", "dominant_color_2", "text_color") in color_tokens:
        dominant[FontColorRole.DOMINANT_2] = ColorVariant(
            base=color_tokens[("text", "dominant_color_2", "text_color")]
        )
    if ("text", "accent", "text_color") in color_tokens:
        dominant[FontColorRole.ACCENT] = ColorVariant(
            base=color_tokens[("text", "accent", "text_color")]
        )
    
    # Map background colors to BackgroundColorRole
    if ("container", "bg_dominant_1", "bg_color") in color_tokens:
        background_colors[BackgroundColorRole.DOMINANT_1] = ColorVariant(
            base=color_tokens[("container", "bg_dominant_1", "bg_color")]
        )
    if ("container", "bg_dominant_2", "bg_color") in color_tokens:
        background_colors[BackgroundColorRole.DOMINANT_2] = ColorVariant(
            base=color_tokens[("container", "bg_dominant_2", "bg_color")]
        )
    if ("container", "bg_accent_1", "bg_color") in color_tokens:
        background_colors[BackgroundColorRole.ACCENT] = ColorVariant(
            base=color_tokens[("container", "bg_accent_1", "bg_color")]
        )
    
    # Map aux colors
    if ("star", "star_color_1", "bg_color") in color_tokens:
        aux[AuxColorRole.STAR_COLOR_1] = ColorVariant(
            base=color_tokens[("star", "star_color_1", "bg_color")]
        )
    if ("star", "star_color_2", "bg_color") in color_tokens:
        aux[AuxColorRole.STAR_COLOR_2] = ColorVariant(
            base=color_tokens[("star", "star_color_2", "bg_color")]
        )
    if ("icon", "special_element_color_1", "bg_color") in color_tokens:
        aux[AuxColorRole.SPECIAL_1] = ColorVariant(
            base=color_tokens[("icon", "special_element_color_1", "bg_color")]
        )
    if ("icon", "special_element_color_2", "bg_color") in color_tokens:
        aux[AuxColorRole.SPECIAL_2] = ColorVariant(
            base=color_tokens[("icon", "special_element_color_2", "bg_color")]
        )
    if ("media_border", "media_border_color", "bg_color") in color_tokens:
        aux[AuxColorRole.MEDIA_BORDER] = ColorVariant(
            base=color_tokens[("media_border", "media_border_color", "bg_color")]
        )
    
    return BrandPalette(
        dominant=dominant,
        aux=aux,
        background_colors=background_colors,
    )


def _parse_font_token(font_token: Any) -> Dict[str, str]:
    """
    Parses font token - supports both old string format and new dict format.
    Old format: "family | style | weight | size"
    New format: {"font_lookup_key": "family|weight|style", "font_size_px": int}
    Returns dict with font-family, font-style, font-weight, font-size
    """
    if isinstance(font_token, dict):
        # New format: extract from font_lookup_key and font_size_px
        lookup_key = font_token.get("font_lookup_key", "")
        size_px = font_token.get("font_size_px", 16)
        parts = lookup_key.split("|")
        if len(parts) == 3:
            family, weight, style = parts
            return {
                "font-family": family,
                "font-style": style,
                "font-weight": str(weight),
                "font-size": f"{size_px}px",
            }
        return {}
    elif isinstance(font_token, str):
        # Old format: "family | style | weight | size"
        parts = [p.strip() for p in font_token.split("|")]
        if len(parts) == 4:
            family, style, weight, size = parts
            return {
                "font-family": family,
                "font-style": style,
                "font-weight": str(weight),
                "font-size": f"{size}px",
            }
    return {}


def _font_tokens_to_overrides(
    font_tokens: Dict[Tuple[str, str, str], str]
) -> Tuple[Dict[TextRole, Dict[str, str]], Dict[ButtonVariant, Dict[str, Dict[str, str]]]]:
    """
    Converts font tokens to text and button overrides.
    
    Returns:
        (text_overrides, button_overrides)
    """
    text_overrides: Dict[TextRole, Dict[str, str]] = {}
    button_overrides: Dict[ButtonVariant, Dict[str, Dict[str, str]]] = {}
    
    # Text role mapping
    text_role_map = {
        "main_heading": TextRole.MAIN_HEADING,
        "section_heading": TextRole.SECTION_HEADING,
        "subheading": TextRole.SUBHEADING,
        "body_text": TextRole.BODY_TEXT,
        "auxillary_text": TextRole.AUX_TEXT,
    }
    
    # Button variant mapping
    button_variant_map = {
        "light": ButtonVariant.LIGHT,
        "dark": ButtonVariant.DARK,
    }
    
    # Process text tokens
    # Font tokens use 2-tuples (element, key), not 3-tuples like color tokens
    for key_tuple, font_token in font_tokens.items():
        if len(key_tuple) == 2:
            element, key = key_tuple
        elif len(key_tuple) == 3:
            element, key, key_type = key_tuple
        else:
            continue
            
        if element == "text" and key in text_role_map:
            role = text_role_map[key]
            font_props = _parse_font_token(font_token)
            if font_props:
                text_overrides[role] = font_props
    
    # Process button tokens
    for key_tuple, font_token in font_tokens.items():
        if len(key_tuple) == 2:
            element, key = key_tuple
        elif len(key_tuple) == 3:
            element, key, key_type = key_tuple
        else:
            continue
            
        if element == "button" and key in button_variant_map:
            variant = button_variant_map[key]
            font_props = _parse_font_token(font_token)
            if font_props:
                # Button overrides need nested structure: {variant: {prop: {'base': value}}}
                if variant not in button_overrides:
                    button_overrides[variant] = {}
                for prop, value in font_props.items():
                    if prop not in button_overrides[variant]:
                        button_overrides[variant][prop] = {}
                    button_overrides[variant][prop]["base"] = value
    
    return text_overrides, button_overrides


def _color_tokens_to_button_overrides(
    color_tokens: Dict[Tuple[str, str, str], str]
) -> Dict[ButtonVariant, Dict[str, Dict[str, str]]]:
    """
    Converts button color tokens to button overrides.
    Maps button text_color and bg_color to button style overrides.
    """
    button_overrides: Dict[ButtonVariant, Dict[str, Dict[str, str]]] = {}
    
    # Button variant mapping
    button_variant_map = {
        "light": ButtonVariant.LIGHT,
        "dark": ButtonVariant.DARK,
    }
    
    # Process button color tokens
    for (element, key, key_type), color_value in color_tokens.items():
        if element == "button" and key in button_variant_map:
            variant = button_variant_map[key]
            if variant not in button_overrides:
                button_overrides[variant] = {}
            
            if key_type == "text_color":
                if "color" not in button_overrides[variant]:
                    button_overrides[variant]["color"] = {}
                button_overrides[variant]["color"]["base"] = color_value
            elif key_type == "bg_color":
                if "background-color" not in button_overrides[variant]:
                    button_overrides[variant]["background-color"] = {}
                button_overrides[variant]["background-color"]["base"] = color_value
    
    return button_overrides


# ---- create custom style pack from user input -----------------------------

def create_custom_brand_style_pack_with_preview(
    *,
    palette_input: Dict[str, str],
    font_family: str,
    include_mobile: bool = True,
    output_path: Optional[str] = None,
) -> tuple[BrandStylePack, str]:
    """
    Creates a customized brand style pack from simple user inputs.
    
    Args:
        palette_input: Dict with keys 'primary', 'secondary', 'accent', 'background'
            Example: {'primary': '#FFB5C2', 'secondary': '#B8A5D6', 'accent': '#E8DEF8', 'background': '#FAFAFA'}
        font_family: Font family string
            Example: '"Londrina Solid", sans-serif'
        include_mobile: Whether to include mobile variants
        output_path: Optional path to save HTML preview
    
    Returns:
        tuple[BrandStylePack, str]: The created style pack and HTML preview string
    
    Example:
        style_pack, html = create_custom_brand_style_pack_with_preview(
            palette_input={'primary': '#FFB5C2', 'secondary': '#B8A5D6', 'accent': '#E8DEF8', 'background': '#FAFAFA'},
            font_family='"Londrina Solid", sans-serif',
            output_path="preview.html"
        )
    """
    
    # Convert user inputs to tokens
    color_tokens = palette_to_element_tokens(palette_input)
    font_result = font_to_element_tokens_and_manifest(font_family)
    font_tokens = font_result["element_tokens"]  # Extract element tokens
    fonts_manifest = font_result["fonts"]  # Extract fonts manifest
    
    # Convert tokens to BrandPalette and overrides
    custom_palette = _tokens_to_brand_palette(color_tokens)
    text_overrides, font_button_overrides = _font_tokens_to_overrides(font_tokens)
    color_button_overrides = _color_tokens_to_button_overrides(color_tokens)
    
    # Merge button overrides (font + color)
    button_overrides: Dict[ButtonVariant, Dict[str, Dict[str, str]]] = {}
    for variant in [ButtonVariant.LIGHT, ButtonVariant.DARK]:
        button_overrides[variant] = {}
        # Add color overrides
        if variant in color_button_overrides:
            button_overrides[variant].update(color_button_overrides[variant])
        # Add font overrides
        if variant in font_button_overrides:
            for prop, value_dict in font_button_overrides[variant].items():
                if prop not in button_overrides[variant]:
                    button_overrides[variant][prop] = {}
                button_overrides[variant][prop].update(value_dict)
    
    # Use merged button overrides or None if empty
    final_button_overrides = button_overrides if button_overrides else None
    
    # Convert fonts manifest to BrandFont objects
    fonts_dict: Dict[str, BrandFont] = {}
    for lookup_key, font_data in fonts_manifest.items():
        fonts_dict[lookup_key] = BrandFont(
            font_lookup_key=font_data["font_lookup_key"],
            readable_font_lookup_key=font_data["readable_font_lookup_key"],
            brand_url=font_data.get("brand_url") or "",
            button_role=font_data.get("button_role"),
            text_role=font_data.get("text_role"),
            readable_font_family=font_data["readable_font_family"],
            readable_font_weight=font_data["readable_font_weight"],
            readable_font_style=font_data["readable_font_style"],
            font_family=font_data["font_family"],
            fallback_font_family=font_data.get("fallback_font_family"),
            font_weight=font_data["font_weight"],
            font_style=font_data["font_style"],
            font_files=font_data.get("font_files", {}),
        )
    
    # Create style pack with custom palette and overrides
    # Pass original palette_input to display in HTML
    style_pack, html = create_brand_style_pack_with_preview(
        palette=custom_palette,
        include_mobile=include_mobile,
        button_overrides=final_button_overrides,
        text_overrides=text_overrides if text_overrides else None,
        fonts=fonts_dict,
        original_palette_input=palette_input,
        output_path=output_path,
    )
    
    return style_pack, html

# ---- create style pack with HTML preview -------------------------------------
def create_brand_style_pack_with_preview(
    *,
    palette: Optional[BrandPalette] = None,
    include_mobile: bool = True,
    button_overrides: Optional[Dict[ButtonVariant, Dict[str, Dict[str, str]]]] = None,
    text_overrides: Optional[Dict[TextRole, Dict[str, str]]] = None,
    fonts: Optional[Dict[str, BrandFont]] = None,
    original_palette_input: Optional[Dict[str, str]] = None,
    output_path: Optional[str] = None,
) -> tuple[BrandStylePack, str]:
    """
    Creates a base brand style pack and generates a comprehensive HTML preview.
    
    Returns:
        tuple[BrandStylePack, str]: The created style pack and the HTML preview string
    
    The HTML preview includes:
    - All button variants (desktop + mobile if requested)
    - All text roles (desktop + mobile if requested)
    - Color palette swatches (dominant, aux, background colors)
    - Font information
    - Style pack metadata
    
    Example:
        style_pack, html = create_brand_style_pack_with_preview(
            button_overrides={
                ButtonVariant.ADD_TO_CART: {
                    'background-color': {'base': '#2E5BFF', 'hover': '#2347CC'}
                }
            },
            output_path="preview.html"
        )
    """
    # Create the style pack
    style_pack = build_base_brand_style_pack(
        palette=palette,
        include_mobile=include_mobile,
        fonts=fonts,
        button_overrides=button_overrides,
        text_overrides=text_overrides,
    )
    
    # Generate HTML preview
    html = _generate_comprehensive_preview_html(style_pack, include_mobile=include_mobile, original_palette_input=original_palette_input)
    
    # Write to file if requested
    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html)
    
    return style_pack, html


def _get_enum_value(obj: Any) -> str:
    """Safely extract value from enum or return string if already a string."""
    if hasattr(obj, 'value'):
        return str(obj.value)
    return str(obj)


def _generate_comprehensive_preview_html(
    style_pack: BrandStylePack,
    include_mobile: bool = True,
    original_palette_input: Optional[Dict[str, str]] = None,
) -> str:
    """
    Generates a comprehensive HTML preview of the brand style pack.
    Includes buttons, text, color palette, fonts, and metadata.
    """
    css_rules: list[str] = []
    button_cards: list[str] = []
    text_cards: list[str] = []
    
    # --- Buttons Section ---
    for variant, role_variants in style_pack.button.items():
        # Desktop
        desktop_exemplar = role_variants.desktop
        if desktop_exemplar:
            variant_val = _get_enum_value(variant)
            variant_str = variant_val.replace(' ', '-')
            cls = f"wwai-btn-{variant_str}-desktop-{uuid4().hex[:6]}"
            base_props, hover_props = _split_hover(desktop_exemplar.all_computed_styles)
            css_rules.append(f".{cls} {{\n{_dict_to_css(base_props)}}}")
            if hover_props:
                css_rules.append(f".{cls}:hover {{\n{_dict_to_css(hover_props)}}}")
            demo_html = _inject_class(desktop_exemplar.element, cls)
            button_cards.append(_card(f"Button · {variant_val} · Desktop", demo_html))
        
        # Mobile
        if include_mobile and role_variants.mobile:
            mobile_exemplar = role_variants.mobile
            variant_val = _get_enum_value(variant)
            variant_str = variant_val.replace(' ', '-')
            cls = f"wwai-btn-{variant_str}-mobile-{uuid4().hex[:6]}"
            base_props, hover_props = _split_hover(mobile_exemplar.all_computed_styles)
            css_rules.append(f".{cls} {{\n{_dict_to_css(base_props)}}}")
            if hover_props:
                css_rules.append(f".{cls}:hover {{\n{_dict_to_css(hover_props)}}}")
            demo_html = _inject_class(mobile_exemplar.element, cls)
            button_cards.append(_card(f"Button · {variant_val} · Mobile", demo_html))
    
    # --- Text Section ---
    for role, role_variants in style_pack.text.items():
        # Desktop
        desktop_exemplar = role_variants.desktop
        if desktop_exemplar:
            role_val = _get_enum_value(role)
            role_str = role_val.replace('_', '-')
            cls = f"wwai-text-{role_str}-desktop-{uuid4().hex[:6]}"
            base_props, _ = _split_hover(desktop_exemplar.all_computed_styles)
            css_rules.append(f".{cls} {{\n{_dict_to_css(base_props)}}}")
            demo_html = _inject_class(desktop_exemplar.element, cls)
            role_display = role_val.replace('_', ' ').title()
            text_cards.append(_card(f"Text · {role_display} · Desktop", demo_html))
        
        # Mobile
        if include_mobile and role_variants.mobile:
            mobile_exemplar = role_variants.mobile
            role_val = _get_enum_value(role)
            role_str = role_val.replace('_', '-')
            cls = f"wwai-text-{role_str}-mobile-{uuid4().hex[:6]}"
            base_props, _ = _split_hover(mobile_exemplar.all_computed_styles)
            css_rules.append(f".{cls} {{\n{_dict_to_css(base_props)}}}")
            demo_html = _inject_class(mobile_exemplar.element, cls)
            role_display = role_val.replace('_', ' ').title()
            text_cards.append(_card(f"Text · {role_display} · Mobile", demo_html))
    
    # --- Color Palette Section ---
    palette = style_pack.palette
    color_cards: list[str] = []
    
    # Dominant colors
    if palette.dominant:
        for role, color_variant in palette.dominant.items():
            color = color_variant.base if color_variant else "#000000"
            role_display = _get_enum_value(role).replace('_', ' ').title()
            color_cards.append(_color_swatch_card(f"Font: {role_display}", color))
    
    # Aux colors
    if palette.aux:
        for role, color_variant in palette.aux.items():
            color = color_variant.base if color_variant else "#000000"
            role_display = _get_enum_value(role).replace('_', ' ').title()
            color_cards.append(_color_swatch_card(f"Aux: {role_display}", color))
    
    # Background colors
    if palette.background_colors:
        for role, color_variant in palette.background_colors.items():
            color = color_variant.base if color_variant else "#000000"
            role_display = _get_enum_value(role).replace('_', ' ').title()
            color_cards.append(_color_swatch_card(f"BG: {role_display}", color))
    
    # --- Fonts Section ---
    font_cards: list[str] = []
    font_face_rules: list[str] = []
    
    if style_pack.fonts:
        for font_key, font_info in style_pack.fonts.items():
            font_family = font_info.font_family
            font_weight = font_info.font_weight
            font_style = font_info.font_style
            fallback = font_info.fallback_font_family or "sans-serif"
            
            # Generate @font-face rules for each font file format
            font_family_quoted = f'"{font_family}"'
            font_family_css = f'{font_family_quoted}, {fallback}'
            
            if font_info.font_files:
                # Build src URLs for all available formats
                src_urls = []
                for format_type, url in font_info.font_files.items():
                    src_urls.append(f"url('{url}') format('{format_type}')")
                
                if src_urls:
                    src_declaration = ",\n    ".join(src_urls)
                    font_face_rule = f"""@font-face {{
  font-family: {font_family_quoted};
  font-style: {font_style};
  font-weight: {font_weight};
  font-display: swap;
  src: {src_declaration};
}}"""
                    font_face_rules.append(font_face_rule)
            
            # Create font card
            font_cards.append(_font_card(font_family, font_family_css, font_weight, font_style))
    else:
        font_cards.append(_font_card("Default System Font", "system-ui, -apple-system, Segoe UI, Roboto, Ubuntu, Cantarell, Noto Sans, Helvetica Neue, Arial, sans-serif", "400", "normal"))
    
    # --- Original Palette Input Section ---
    original_palette_cards: list[str] = []
    if original_palette_input:
        # Display primary, secondary, accent, background colors
        color_keys = ['primary', 'secondary', 'accent', 'background']
        for key in color_keys:
            if key in original_palette_input:
                color = original_palette_input[key]
                original_palette_cards.append(_color_swatch_card(key.title(), color))
        
        # Display metadata if present
        if 'palette_id' in original_palette_input or 'category' in original_palette_input:
            metadata_text = []
            if 'palette_id' in original_palette_input:
                metadata_text.append(f"ID: {original_palette_input['palette_id']}")
            if 'category' in original_palette_input:
                metadata_text.append(f"Category: {original_palette_input['category']}")
            if metadata_text:
                metadata_html = " · ".join(metadata_text)
                original_palette_cards.append(f"""
      <div class="card">
        <div class="title">Metadata</div>
        <div style="font-size: 12px; color: #6B7280; margin-top: 8px;">{metadata_html}</div>
      </div>
    """)
    
    # Assemble final HTML
    css_content = "\n".join(css_rules)
    font_face_content = "\n".join(font_face_rules)
    buttons_content = "".join(button_cards) if button_cards else '<div class="card"><div class="title">No buttons available</div></div>'
    text_content = "".join(text_cards) if text_cards else '<div class="card"><div class="title">No text styles available</div></div>'
    colors_content = "".join(color_cards) if color_cards else '<div class="card"><div class="title">No colors defined</div></div>'
    fonts_content = "".join(font_cards) if font_cards else '<div class="card"><div class="title">No fonts defined</div></div>'
    original_palette_content = "".join(original_palette_cards) if original_palette_cards else ""
    
    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1"/>
  <title>WWAI Brand Style Pack Preview</title>
  <style>
    :root {{ font-family: system-ui, -apple-system, Segoe UI, Roboto, Ubuntu, Cantarell, Noto Sans, Helvetica Neue, Arial, sans-serif; }}
    body {{ margin: 0; padding: 24px; background: #F7F7F9; color: #0B1220; }}
    h1 {{ margin: 0 0 8px; font-size: 24px; font-weight: 700; }}
    h2 {{ margin: 32px 0 16px; font-size: 18px; font-weight: 600; color: #374151; border-bottom: 2px solid #E5E7EB; padding-bottom: 8px; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 16px; margin-bottom: 32px; }}
    .card {{ background: #FFF; border: 1px solid rgba(0,0,0,.06); border-radius: 12px; padding: 14px; box-shadow: 0 2px 10px rgba(0,0,0,.04); }}
    .title {{ font-size: 12px; color: #667085; margin-bottom: 12px; font-weight: 500; }}
    .demo {{ display: flex; align-items: center; justify-content: center; min-height: 64px; padding: 8px; }}
    button {{ cursor: pointer; }}
    .color-swatch {{ width: 100%; height: 80px; border-radius: 8px; margin-bottom: 8px; border: 1px solid rgba(0,0,0,.1); }}
    .color-code {{ font-family: 'Monaco', 'Menlo', monospace; font-size: 11px; color: #6B7280; }}
    .metadata {{ background: #F9FAFB; border-radius: 8px; padding: 16px; margin-top: 32px; }}
    .metadata-item {{ margin: 8px 0; font-size: 14px; }}
    .metadata-label {{ font-weight: 600; color: #374151; display: inline-block; min-width: 120px; }}
    .metadata-value {{ color: #6B7280; }}
    /* Font face declarations */
    {font_face_content}
    /* Generated styles */
    {css_content}
  </style>
</head>
<body>
  <h1>WWAI Brand Style Pack · Preview</h1>
  
  <div class="metadata">
    <div class="metadata-item">
      <span class="metadata-label">Version:</span>
      <span class="metadata-value">{style_pack.version}</span>
    </div>
    {f'<div class="metadata-item"><span class="metadata-label">Brand URL:</span><span class="metadata-value">{style_pack.brand_url or "N/A"}</span></div>' if style_pack.brand_url else ''}
    <div class="metadata-item">
      <span class="metadata-label">Mobile Variants:</span>
      <span class="metadata-value">{'Included' if include_mobile else 'Desktop Only'}</span>
    </div>
  </div>
  
  {f'<h2>Original Palette Input</h2><div class="grid">{original_palette_content}</div>' if original_palette_content else ''}
  
  <h2>Buttons</h2>
  <div class="grid">
    {buttons_content}
  </div>
  
  <h2>Text Styles</h2>
  <div class="grid">
    {text_content}
  </div>
  
  <h2>Color Palette</h2>
  <div class="grid">
    {colors_content}
  </div>
  
  <h2>Fonts</h2>
  <div class="grid">
    {fonts_content}
  </div>
</body>
</html>"""
    
    return html


def _color_swatch_card(label: str, color: str) -> str:
    """Creates a card showing a color swatch."""
    return f"""
      <div class="card">
        <div class="title">{label}</div>
        <div class="color-swatch" style="background-color: {color};"></div>
        <div class="color-code">{color}</div>
      </div>
    """


def _font_card(name: str, family: str, weight: str = "400", style: str = "normal") -> str:
    """Creates a card showing font information with proper font rendering."""
    return f"""
      <div class="card">
        <div class="title">Font: {name}</div>
        <div style="font-family: {family}; font-size: 16px; font-weight: {weight}; font-style: {style}; line-height: 1.5; margin-top: 8px;">
          The quick brown fox jumps over the lazy dog
        </div>
        <div class="color-code" style="margin-top: 8px;">{family}</div>
        <div class="color-code" style="margin-top: 4px; font-size: 10px;">Weight: {weight} · Style: {style}</div>
      </div>
    """
