from __future__ import annotations
from typing import Dict, Any, Optional, List
import re
from template_json_builder.models.schema_and_code.element_level_properties import ElementInfo, PropertyFieldType
from template_json_builder.models.autopop_dataclasses.prompt_spec.brand_palette import (
    BrandStylePack, RoleVariants, BrandElementComputedStyle,
    ColorVariant, FontColorRole, ButtonVariant, Device, TextRole, BrandPalette,
    PaletteTypeEnum, PaletteColorChoices, ColorPalette, ColorPaletteInputModel
)

import logging
logger = logging.getLogger(__name__)
    
def _coerce_field_type(ft) -> Optional[PropertyFieldType]:
    if ft is None:
        return None
    if isinstance(ft, PropertyFieldType):
        return ft
    try:
        # ft may be "CONTENT", "CSS_PROPERTY", etc.
        return PropertyFieldType(str(ft))
    except Exception:
        return None

# simple regex for tag & attributes

_ATTR_RE_CACHE: dict[str, re.Pattern] = {}

_TAG_RE = re.compile(r"<\s*([a-zA-Z0-9]+)(\s|>|/>)")

def _attr_from_html(html: Optional[str], attr: str) -> Optional[str]:
    if not html:
        return None
    key = attr.lower()
    pat = _ATTR_RE_CACHE.get(key)
    if not pat:
        # attr="...", attr='...', or attr=bareword
        pat = re.compile(rf"""{re.escape(key)}\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))""", re.I)
        _ATTR_RE_CACHE[key] = pat
    m = pat.search(html)
    if not m:
        return None
    return m.group(1) or m.group(2) or m.group(3)


def _first_tag_name(html: Optional[str]) -> Optional[str]:
    if not html:
        return None
    m = _TAG_RE.search(html)
    return m.group(1).lower() if m else None


def _four_sides_from_css(css: Dict[str, Any], base: str, suffix: str = "") -> Optional[tuple[str, str, str, str]]:
    """
    Read top/right/bottom/left for a 'base' CSS family.
    Example: base='border-color' -> border-top-color, border-right-color, ...
             base='border-width' -> border-top-width, ...
             base='border-style' -> border-top-style, ...
    suffix can be ':hover' etc.
    Returns None if any side is missing.
    """
    t = css.get(f"border-top-{base.split('-')[-1]}{suffix}")
    r = css.get(f"border-right-{base.split('-')[-1]}{suffix}")
    b = css.get(f"border-bottom-{base.split('-')[-1]}{suffix}")
    l = css.get(f"border-left-{base.split('-')[-1]}{suffix}")
    if any(v is None for v in (t, r, b, l)):
        return None
    return str(t).strip(), str(r).strip(), str(b).strip(), str(l).strip()


def _four_corners_radius(css: Dict[str, Any], suffix: str = "") -> Optional[tuple[str, str, str, str]]:
    tl = css.get(f"border-top-left-radius{suffix}")
    tr = css.get(f"border-top-right-radius{suffix}")
    br = css.get(f"border-bottom-right-radius{suffix}")
    bl = css.get(f"border-bottom-left-radius{suffix}")
    if any(v is None for v in (tl, tr, br, bl)):
        return None
    return str(tl).strip(), str(tr).strip(), str(br).strip(), str(bl).strip()


def _from_css(node, prop: str) -> Optional[str]:
    css = node.all_computed_styles or {}
    val = css.get(prop)
    return val.strip() if isinstance(val, str) else val


def _collapse_box(values: tuple[str, str, str, str]) -> str:
    """
    Collapse 4-sides into CSS shorthand:
      - all equal -> one token
      - top/bottom equal and left/right equal -> "T R" (2-value form)
      - top != bottom or left != right -> "T R B L" (4-value form)
    """
    t, r, b, l = values
    if t == r == b == l:
        return t
    if t == b and r == l:
        return f"{t} {r}"
    return f"{t} {r} {b} {l}"


class BrandStylesProvider:
    def __init__(self, pack: BrandStylePack):
        self.pack = pack

    def _pick_node(self, rv: Optional[RoleVariants], device: Optional[Device]) -> Optional[BrandElementComputedStyle]:
        if not rv:
            return None
        if device == Device.DESKTOP:
            return rv.desktop or rv.mobile
        if device == Device.MOBILE:
            return rv.mobile or rv.desktop
        return rv.desktop or rv.mobile

    def _norm_color(self, s: Optional[str]) -> Optional[str]:
        if not s:
            return None
        return s.strip()

    def _extract_color_variant_from_styles(self, css: Dict[str, Any], prop: str) -> ColorVariant:
        def v(key: str) -> Optional[str]:
            return self._norm_color(css.get(key))

        if prop in ("background", "background-color"):
            base  = v("background-color") or v("background")
            hover = v("background-color:hover") or v("background:hover")
            return ColorVariant(base=base, hover=hover)

        base  = v(prop)
        hover = v(f"{prop}:hover")
        return ColorVariant(base=base, hover=hover)

    def _button_background_from_node(self, node: BrandElementComputedStyle) -> ColorVariant:
        css = node.all_computed_styles or {}
        return self._extract_color_variant_from_styles(css, "background-color")

    # --- lists ---

    def get_list_of_background_colors(self, return_label: bool = False):
        palette = getattr(self.pack, "palette", None) or BrandPalette()
        if return_label:
            colors = []
            for role, color_value in (palette.background_colors or {}).items():
                if color_value:
                    # Handle both ColorVariant objects and direct strings
                    if hasattr(color_value, 'base') and color_value.base:
                        colors.append((role, color_value.base))
                    elif isinstance(color_value, str):
                        colors.append((role, color_value))
            return colors
        else:
            colors = []
            for color_value in (palette.background_colors or {}).values():
                if color_value:
                    # Handle both ColorVariant objects and direct strings
                    if hasattr(color_value, 'base') and color_value.base:
                        colors.append(color_value.base)
                    elif isinstance(color_value, str):
                        colors.append(color_value)
            return colors

    def list_button_backgrounds(self, device: Optional[Device] = None, return_label: bool = False):
        if return_label:
            out = []
            for variant, rv in (self.pack.button or {}).items():
                node = self._pick_node(rv, device)
                if not node:
                    continue
                cv = self._button_background_from_node(node)
                if cv and cv.base:
                    out.append((variant, cv.base))
            return out
        else:
            out = []
            for _, rv in (self.pack.button or {}).items():
                node = self._pick_node(rv, device)
                if not node:
                    continue
                cv = self._button_background_from_node(node)
                if cv and cv.base:
                    out.append(cv.base)
            return out

    def get_button_background(self, variant: ButtonVariant, device: Optional[Device] = None) -> Optional[ColorVariant]:
        rv = (self.pack.button or {}).get(variant)
        if not rv:
            return None
        node = self._pick_node(rv, device)
        if not node:
            return None
        return self._button_background_from_node(node)

    def _get_button_backgrounds_dict(self, device: Optional[Device] = None) -> Dict[ButtonVariant, ColorVariant]:
        out = {}
        for variant, rv in (self.pack.button or {}).items():
            node = self._pick_node(rv, device)
            if not node:
                continue
            out[variant] = self._button_background_from_node(node)
        return out

    def list_text_font_colors(self, return_label: bool = False):
        dom = (self.pack.palette or BrandPalette()).dominant or {}
        if return_label:
            out = []
            for role, cv in dom.items():
                if cv and cv.base:
                    # role may be Enum or str
                    label = getattr(role, "value", role)
                    out.append((label, cv.base))
            return out
        else:
            return [cv.base for cv in dom.values() if cv and cv.base]

    def get_color_from_text_role(self, role: FontColorRole) -> Optional[ColorVariant]:
        dom = (self.pack.palette or BrandPalette()).dominant or {}
        return dom.get(role) or dom.get(getattr(role, "value", role))

    # --- aux buckets ---

    def list_icon_colors(self, return_label: bool = False):
        aux = (self.pack.palette or BrandPalette()).aux or {}
        keys = {"special_element_color_1", "special_element_color_2"}
        if return_label:
            return [(getattr(k, "value", k), v.base) for k, v in aux.items() if v and v.base and getattr(k, "value", k) in keys]
        return [v.base for k, v in aux.items() if v and v.base and getattr(k, "value", k) in keys]

    def list_star_colors(self, return_label: bool = False):
        aux = (self.pack.palette or BrandPalette()).aux or {}
        keys = {"star_color_1", "star_color_2"}
        if return_label:
            return [(getattr(k, "value", k), v.base) for k, v in aux.items() if v and v.base and getattr(k, "value", k) in keys]
        return [v.base for k, v in aux.items() if v and v.base and getattr(k, "value", k) in keys]

    def list_media_border_colors(self, return_label: bool = False):
        aux = (self.pack.palette or BrandPalette()).aux or {}
        if return_label:
            return [(getattr(k, "value", k), v.base) for k, v in aux.items() if v and v.base and getattr(k, "value", k) == "media_border_color"]
        return [v.base for k, v in aux.items() if v and v.base and getattr(k, "value", k) == "media_border_color"]

    def get_aux_color_by_role(self, role: str) -> Optional[ColorVariant]:
        return (self.pack.palette or BrandPalette()).aux.get(role)  # role string

    def list_aux_colors(self, return_label: bool = False):
        aux = (self.pack.palette or BrandPalette()).aux or {}
        if return_label:
            return [(getattr(k, "value", k), v.base) for k, v in aux.items() if v and v.base]
        return [v.base for v in aux.values() if v and v.base]

    def get_all_text_colors(self) -> List[tuple[str, Optional[str]]]:
        """
        Extract color field from all TextRole variants in the brand pack.
        
        Returns:
            List of tuples with (role_name, color_value) where color_value is None if missing
        """
        text_colors = {}
        
        for text_role in TextRole:
            rv = (self.pack.text or {}).get(text_role)
            node = self._pick_node(rv, None)  # Use default device handling
            
            color_value = None
            if node and node.all_computed_styles:
                color_value = self._from_css(node, "color")
            
            text_colors[text_role.value] = color_value
        
        return text_colors

    def get_all_button_colors(self) -> List[tuple[str, Optional[str]]]:
        """
        Extract color field from all ButtonVariant types in the brand pack.
        
        Returns:
            List of tuples with (variant_name, color_value) where color_value is None if missing
        """
        button_colors = {}
        
        for button_variant in ButtonVariant:
            rv = (self.pack.button or {}).get(button_variant)
            node = self._pick_node(rv, None)  # Use default device handling
            
            color_value = None
            if node and node.all_computed_styles:
                color_value = self._from_css(node, "background-color")
            
            button_colors[button_variant.value] = color_value
        
        return button_colors

    def get_all_text_content(self) -> List[tuple[str, Optional[str]]]:
        """
        Extract text content from all TextRole variants in the brand pack.
        Applies same content cleaning mechanics as populate_text_open_fields.
        
        Returns:
            List of tuples with (role_name, content_value) where content_value is None if missing
        """
        text_content = {}
        
        for text_role in TextRole:
            rv = (self.pack.text or {}).get(text_role)
            node = self._pick_node(rv, None)  # Use default device handling
            
            content_value = None
            if node and node.element_text_content:
                txt = (node.element_text_content or "").strip()
                if txt:
                    # Same logic as populate_text_open_fields - return raw content for text
                    content_value = node.element_text_content
            
            text_content[text_role.value] = content_value
        
        return text_content

    def get_all_button_content(self) -> List[tuple[str, Optional[str]]]:
        """
        Extract text content from all ButtonVariant types in the brand pack.
        Applies same content cleaning mechanics as populate_button_open_fields.
        
        Returns:
            List of tuples with (variant_name, content_value) where content_value is None if missing
        """
        button_content = {}
        
        for button_variant in ButtonVariant:
            rv = (self.pack.button or {}).get(button_variant)
            node = self._pick_node(rv, None)  # Use default device handling
            
            content_value = None
            if node and node.element_text_content:
                txt = (node.element_text_content or "").strip()
                if txt:
                    # Same logic as populate_button_open_fields - clean content for buttons
                    content_value = self._clean_text_content_for_shopify(node.element_text_content)
            
            button_content[button_variant.value] = content_value
        
        return button_content

    # reverse lookup
    def find_button_variant_by_color(self, color: str, device: Optional[Device] = None) -> Optional[ButtonVariant]:
        target = self._norm_color(color)
        if not target:
            return None
        for variant, cv in self._get_button_backgrounds_dict(device=device).items():
            if cv and self._norm_color(cv.base) == target:
                return variant
        return None

    # ---------------------------
    # css helpers
    # ---------------------------
    def _from_css(self, node: BrandElementComputedStyle, prop: str) -> Optional[str]:
        if not node or not node.all_computed_styles:
            return None
        val = node.all_computed_styles.get(prop)
        if val is None:
            return None
        s = str(val).strip()
        return s if s else None

    def _resolve_combined_font_family_weight(self, node: BrandElementComputedStyle) -> Optional[str]:
        fam = self._from_css(node, "font-family")
        weight = self._from_css(node, "font-weight")
        if not fam or not weight:
            return None
        fam_clean = fam.split(",")[0].strip().strip('"').strip("'")
        weight_clean = weight
        return f"{fam_clean}|{weight_clean}"

    def _infer_heading_level(self, node: BrandElementComputedStyle) -> Optional[str]:
        if not node or not node.element:
            return None
        m = _TAG_RE.search(node.element.strip())
        if not m:
            return None
        tag = m.group(1).lower()
        allowed = {"div", "h1", "h2", "h3", "h4", "h5", "h6", "p", "span"}
        return tag if tag in allowed else None

    def _clean_text_content_for_shopify(self, text_content: str) -> str:
        """
        Clean text content for Shopify rich text field by:
        1. Removing HTML attributes
        2. Wrapping content in <p> tags
        3. Preserving basic text structure
        """
        if not text_content:
            return ""
        
        # Remove HTML attributes but keep basic tags
        # This regex removes attributes from HTML tags while preserving the tag structure
        cleaned = re.sub(r'<([a-zA-Z0-9]+)\s+[^>]*>', r'<\1>', text_content)
        
        # If the content doesn't already have paragraph tags, wrap it
        if not re.search(r'<p[^>]*>', cleaned):
            # Split by line breaks or multiple spaces to create paragraphs
            paragraphs = re.split(r'\n\s*\n|\r\n\s*\r\n', cleaned.strip())
            if len(paragraphs) > 1:
                # Multiple paragraphs
                wrapped_paragraphs = [f'<p>{p.strip()}</p>' for p in paragraphs if p.strip()]
                return '\n'.join(wrapped_paragraphs)
            else:
                # Single paragraph
                return f'<p>{cleaned.strip()}</p>'
        
        return cleaned.strip()

    def get_shopify_font_options(self) -> list[dict[str, str]]:
        """
        Generate Shopify font options for dropdown/select fields.
        
        Returns:
            List of dictionaries with 'value' and 'label' keys for Shopify schema options
            Format: value="font-family|font-weight", label="font-family font-weight"
            
        Example:
            [
                {"value": "Roboto|400", "label": "Roboto 400"},
                {"value": "Roboto|700", "label": "Roboto 700"},
                {"value": "Arial|400", "label": "Arial 400"}
            ]
        """
        if not self.pack.fonts:
            return []
        
        font_options = []
        
        for font_lookup_key, font in self.pack.fonts.items():
            if not font.font_family:
                continue
            
            # Get font weight, default to '400' if not specified
            font_weight = font.font_weight or '400'
            
            # Create the option
            value = f"{font.font_family}|{font_weight}"
            label = f"{font.font_family} {font_weight}"
            
            font_options.append({
                "value": value,
                "label": label
            })
        
        # Remove duplicates based on value (same font-family|font-weight combination)
        seen_values = set()
        unique_options = []
        for option in font_options:
            if option["value"] not in seen_values:
                seen_values.add(option["value"])
                unique_options.append(option)
        
        # Sort by font family name, then by weight
        unique_options.sort(key=lambda x: (x["label"].split()[0], int(x["value"].split("|")[1]) if x["value"].split("|")[1].isdigit() else 999))
        
        return unique_options

    def get_font_face_declarations(self, include_fallback: bool = False) -> str:
        """
        Generate @font-face declarations for all fonts in the brand palette.
        
        Args:
            include_fallback: Whether to include fallback font-family in the font-face declaration
            
        Returns:
            CSS string containing all @font-face declarations
        """
        if not self.pack.fonts:
            return ""
        
        font_face_declarations = []
        
        for font_lookup_key, font in self.pack.fonts.items():
            if not font.font_files:
                continue
                
            # Build src list with format hints
            src_parts = []
            for format_type, file_url in font.font_files.items():
                if format_type == 'woff2':
                    src_parts.append(f"url('{file_url}') format('woff2')")
                elif format_type == 'woff':
                    src_parts.append(f"url('{file_url}') format('woff')")
                elif format_type == 'ttf':
                    src_parts.append(f"url('{file_url}') format('truetype')")
                elif format_type == 'otf':
                    src_parts.append(f"url('{file_url}') format('opentype')")
                elif format_type == 'eot':
                    src_parts.append(f"url('{file_url}') format('embedded-opentype')")
                else:
                    # Unknown format, just use the URL
                    src_parts.append(f"url('{file_url}')")
            
            if not src_parts:
                continue
            
            # Build font-family name
            font_family = font.font_family
            if include_fallback and font.fallback_font_family:
                font_family = f"{font.font_family}, {font.fallback_font_family}"
            
            # Build the @font-face declaration
            font_face = f"""@font-face {{
    font-family: '{font_family}';
    src: {', '.join(src_parts)};
    font-weight: {font.font_weight or 'normal'};
    font-style: {font.font_style or 'normal'};
    font-display: swap;
}}"""
            
            font_face_declarations.append(font_face)
        
        return '\n\n'.join(font_face_declarations)

    def get_font_face_declaration_for_font(self, font_lookup_key: str, include_fallback: bool = True) -> Optional[str]:
        """
        Generate @font-face declaration for a specific font by its lookup key.
        
        Args:
            font_lookup_key: The lookup key of the font
            include_fallback: Whether to include fallback font-family in the font-face declaration
            
        Returns:
            CSS string containing the @font-face declaration, or None if font not found
        """
        font = self.pack.fonts.get(font_lookup_key)
        if not font or not font.font_files:
            return None
        
        # Build src list with format hints
        src_parts = []
        for format_type, file_url in font.font_files.items():
            if format_type == 'woff2':
                src_parts.append(f"url('{file_url}') format('woff2')")
            elif format_type == 'woff':
                src_parts.append(f"url('{file_url}') format('woff')")
            elif format_type == 'ttf':
                src_parts.append(f"url('{file_url}') format('truetype')")
            elif format_type == 'otf':
                src_parts.append(f"url('{file_url}') format('opentype')")
            elif format_type == 'eot':
                src_parts.append(f"url('{file_url}') format('embedded-opentype')")
            else:
                # Unknown format, just use the URL
                src_parts.append(f"url('{file_url}')")
        
        if not src_parts:
            return None
        
        # Build font-family name
        font_family = font.font_family
        if include_fallback and font.fallback_font_family:
            font_family = f"{font.font_family}, {font.fallback_font_family}"
        
        # Build the @font-face declaration
        font_face = f"""@font-face {{
    font-family: '{font_family}';
    src: {', '.join(src_parts)};
    font-weight: {font.font_weight or 'normal'};
    font-style: {font.font_style or 'normal'};
    font-display: swap;
}}"""
        
        return font_face

    # ---------------------------
    # STRICT population (no fallbacks)
    # ---------------------------
    def populate_text_open_fields(
        self,
        semantic_name: TextRole,
        element_info: ElementInfo,
        device: Optional[Device] = None,
        raise_on_missing: bool = True
    ) -> Dict[str, Any]:
        """
        STRICT resolver for text:
        - Only include fields we can read from computed styles or element HTML.
        - If any requested field can't be resolved, raise with details.
        - No defaults / must_have fallbacks.
        """
        rv = (self.pack.text or {}).get(semantic_name)
        node = self._pick_node(rv, device)
        if not node:
            if raise_on_missing:
                raise RuntimeError(
                f"No computed-style node found for text role '{semantic_name.value}' "
                f"(device={device.value if device else 'auto'})."
                )
            else:
                logger.info(f"No computed-style node found for text role '{semantic_name.value}' "
                f"(device={device.value if device else 'auto'}). Using body text as fallback.")
                rv = (self.pack.text or {}).get(TextRole.BODY_TEXT)
                node = self._pick_node(rv, device)

        resolved: Dict[str, Any] = {}
        missing: Dict[str, str] = {}

        for prop in element_info.properties:
            name = prop.property_field_name
            ptype = _coerce_field_type(prop.styles_info.property_field_type if prop.styles_info else None)

            value: Optional[str] = None

            if ptype == PropertyFieldType.CONTENT:
                # e.g., "text-content"
                if name == "text-content":
                    txt = (node.element_text_content or "").strip() if node.element_text_content else ""
                    if txt:
                        # Clean the content by removing HTML attributes and wrapping in <p> tags for Shopify rich text
                        # value = self._clean_text_content_for_shopify(node.element_text_content)
                        value = node.element_text_content
                    else:
                        missing[name] = "element_text_content empty or not provided"
                else:
                    missing[name] = "unsupported CONTENT field for strict extraction"

            elif ptype == PropertyFieldType.HTML_ATTRIBUTE:
                # e.g., heading_level
                if name == "heading_level":
                    tag = _first_tag_name(node.element)
                    if tag:
                        value = tag
                    else:
                        missing[name] = "unable to infer heading_level from element HTML"
                else:
                    missing[name] = "unsupported HTML_ATTRIBUTE for strict extraction"

            elif ptype == PropertyFieldType.CSS_PROPERTY:
                # special join field for fonts
                if name == "font-family|font-weight":
                    fam = self._from_css(node, "font-family")
                    weight = self._from_css(node, "font-weight")
                    if fam and weight:
                        fam_clean = fam.split(",")[0].strip().strip('"').strip("'")
                        value = f"{fam_clean}|{weight}"
                    else:
                        missing[name] = "font-family and/or font-weight not found in computed styles"
                else:
                    # generic CSS property from computed styles (e.g., color, font-size, text-align, etc.)
                    value = self._from_css(node, name)

                    # Handle property value unit for styling fields.
                    # prop.styles_info.property_value_unit is set, means its set in code
                    # so we need to remove the unit from the value.
                    if prop.styles_info.property_value_unit is not None:
                        if prop.styles_info.property_value_unit == 'px':
                            if value.endswith('px'):
                                value = value[:-2]
                            else:
                                pass
                        else:
                            assert False, "Property value unit is not supported"
                    
                    if not value:
                        missing[name] = f"CSS '{name}' not found in computed styles"

            elif ptype == PropertyFieldType.CSS_PROPERTY_HOVER:
                # hover keys like "color:hover"
                value = self._from_css(node, name)
                if not value:
                    missing[name] = f"CSS hover '{name}' not found in computed styles"

            else:
                # If ptype couldn't be coerced (because of use_enum_values) or is a type we don't support yet
                missing[name] = f"unsupported field type '{prop.styles_info.property_field_type if prop.styles_info else None}' for strict extraction"

            if value is not None:
                resolved[name] = value

        if missing:
            details = "; ".join(f"{k}: {v}" for k, v in missing.items())
            raise RuntimeError(
                f"populate_text_open_fields failed to resolve some fields for role '{semantic_name.value}' "
                f"(device={device.value if device else 'auto'}): {details}"
            )

        return resolved

    # ---------------------------
    # STRICT population for LINKS
    # ---------------------------
    def populate_link_open_fields(
        self,
        semantic_name: TextRole,
        element_info: ElementInfo,
        device: Optional[Device] = None,
        raise_on_missing: bool = True
    ) -> Dict[str, Any]:
        """
        STRICT resolver for link elements:
        - Handles link_font-family|font-weight and link_font-style properties
        - Uses text role semantic names from self.pack.text
        - If any requested field can't be resolved, raise with details.
        """
        rv = (self.pack.text or {}).get(semantic_name)
        node = self._pick_node(rv, device)
        if not node:
            if raise_on_missing:
                raise RuntimeError(
                    f"No computed-style node found for text role '{semantic_name.value}' "
                    f"(device={device.value if device else 'auto'})."
                )
            else:
                logger.info(f"No computed-style node found for text role '{semantic_name.value}' "
                      f"(device={device.value if device else 'auto'}). Using body text as fallback.")
                rv = (self.pack.text or {}).get(TextRole.BODY_TEXT)
                node = self._pick_node(rv, device)

        resolved: Dict[str, Any] = {}
        missing: Dict[str, str] = {}

        for prop in element_info.properties:
            name = prop.property_field_name
            ptype = _coerce_field_type(prop.styles_info.property_field_type if prop.styles_info else None)

            value: Optional[str] = None

            if ptype == PropertyFieldType.CSS_PROPERTY:
                # Handle link_font-family|font-weight
                if name == "link_font-family|font-weight":
                    fam = self._from_css(node, "font-family")
                    weight = self._from_css(node, "font-weight")
                    if fam and weight:
                        fam_clean = fam.split(",")[0].strip().strip('"').strip("'")
                        value = f"{fam_clean}|{weight}"
                    else:
                        missing[name] = "font-family and/or font-weight not found in computed styles"
                # Handle link_font-style
                elif name == "link_font-style":
                    value = self._from_css(node, "font-style")
                    if not value:
                        missing[name] = "font-style not found in computed styles"
                else:
                    # Generic CSS property (strip link_ prefix if present)
                    css_prop_name = name.replace("link_", "") if name.startswith("link_") else name
                    value = self._from_css(node, css_prop_name)
                    
                    missing[name] = f"Link css property not supported: Found CSS '{css_prop_name}' with value '{value}' in computed styles"
            else:
                missing[name] = f"unsupported field type '{prop.styles_info.property_field_type if prop.styles_info else None}' for link extraction"

            if value is not None:
                resolved[name] = value

        if missing and raise_on_missing:
            details = "; ".join(f"{k}: {v}" for k, v in missing.items())
            raise RuntimeError(
                f"populate_link_open_fields failed to resolve some fields for role '{semantic_name.value}' "
                f"(device={device.value if device else 'auto'}): {details}"
            )

        return resolved

    # ---------------------------
    # STRICT population for INPUTS
    # ---------------------------
    def populate_input_open_fields(
        self,
        semantic_name: TextRole,
        element_info: ElementInfo,
        device: Optional[Device] = None,
        raise_on_missing: bool = True
    ) -> Dict[str, Any]:
        """
        STRICT resolver for input elements:
        - Handles input_font-family|font-weight property
        - Uses text role semantic names from self.pack.text
        - If any requested field can't be resolved, raise with details.
        """
        rv = (self.pack.text or {}).get(semantic_name)
        node = self._pick_node(rv, device)
        if not node:
            if raise_on_missing:
                raise RuntimeError(
                    f"No computed-style node found for text role '{semantic_name.value}' "
                    f"(device={device.value if device else 'auto'})."
                )
            else:
                logger.info(f"No computed-style node found for text role '{semantic_name.value}' "
                      f"(device={device.value if device else 'auto'}). Using body text as fallback.")
                rv = (self.pack.text or {}).get(TextRole.BODY_TEXT)
                node = self._pick_node(rv, device)

        resolved: Dict[str, Any] = {}
        missing: Dict[str, str] = {}

        for prop in element_info.properties:
            name = prop.property_field_name
            ptype = _coerce_field_type(prop.styles_info.property_field_type if prop.styles_info else None)

            value: Optional[str] = None

            if ptype == PropertyFieldType.CSS_PROPERTY:
                # Handle input_font-family|font-weight
                if name == "input_font-family|font-weight":
                    fam = self._from_css(node, "font-family")
                    weight = self._from_css(node, "font-weight")
                    if fam and weight:
                        fam_clean = fam.split(",")[0].strip().strip('"').strip("'")
                        value = f"{fam_clean}|{weight}"
                    else:
                        missing[name] = "font-family and/or font-weight not found in computed styles"
                else:
                    # Generic CSS property (strip input_ prefix if present)
                    css_prop_name = name.replace("input_", "") if name.startswith("input_") else name
                    value = self._from_css(node, css_prop_name)
                    missing[name] = f"Input css property not supported: Found CSS '{css_prop_name}' with value '{value}' in computed styles"
            else:
                missing[name] = f"unsupported field type '{prop.styles_info.property_field_type if prop.styles_info else None}' for input extraction"

            if value is not None:
                resolved[name] = value

        if missing and raise_on_missing:
            details = "; ".join(f"{k}: {v}" for k, v in missing.items())
            raise RuntimeError(
                f"populate_input_open_fields failed to resolve some fields for role '{semantic_name.value}' "
                f"(device={device.value if device else 'auto'}): {details}"
            )

        return resolved

    # ---------------------------
    # STRICT population for CHECKBOXES
    # ---------------------------
    def populate_checkbox_open_fields(
        self,
        semantic_name: TextRole,
        element_info: ElementInfo,
        device: Optional[Device] = None,
        raise_on_missing: bool = True
    ) -> Dict[str, Any]:
        """
        STRICT resolver for checkbox elements:
        - Handles checkbox_font-family|font-weight property
        - Uses text role semantic names from self.pack.text
        - If any requested field can't be resolved, raise with details.
        """
        rv = (self.pack.text or {}).get(semantic_name)
        node = self._pick_node(rv, device)
        if not node:
            if raise_on_missing:
                raise RuntimeError(
                    f"No computed-style node found for text role '{semantic_name.value}' "
                    f"(device={device.value if device else 'auto'})."
                )
            else:
                logger.info(f"No computed-style node found for text role '{semantic_name.value}' "
                      f"(device={device.value if device else 'auto'}). Using body text as fallback.")
                rv = (self.pack.text or {}).get(TextRole.BODY_TEXT)
                node = self._pick_node(rv, device)

        resolved: Dict[str, Any] = {}
        missing: Dict[str, str] = {}

        for prop in element_info.properties:
            name = prop.property_field_name
            ptype = _coerce_field_type(prop.styles_info.property_field_type if prop.styles_info else None)

            value: Optional[str] = None

            if ptype == PropertyFieldType.CSS_PROPERTY:
                # Handle checkbox_font-family|font-weight
                if name == "checkbox_font-family|font-weight":
                    fam = self._from_css(node, "font-family")
                    weight = self._from_css(node, "font-weight")
                    if fam and weight:
                        fam_clean = fam.split(",")[0].strip().strip('"').strip("'")
                        value = f"{fam_clean}|{weight}"
                    else:
                        missing[name] = "font-family and/or font-weight not found in computed styles"
                else:
                    # Generic CSS property (strip checkbox_ prefix if present)
                    css_prop_name = name.replace("checkbox_", "") if name.startswith("checkbox_") else name
                    value = self._from_css(node, css_prop_name)
                    missing[name] = f"Checkbox css property not supported: Found CSS '{css_prop_name}' with value '{value}' in computed styles"
            else:
                missing[name] = f"unsupported field type '{prop.styles_info.property_field_type if prop.styles_info else None}' for checkbox extraction"

            if value is not None:
                resolved[name] = value

        if missing and raise_on_missing:
            details = "; ".join(f"{k}: {v}" for k, v in missing.items())
            raise RuntimeError(
                f"populate_checkbox_open_fields failed to resolve some fields for role '{semantic_name.value}' "
                f"(device={device.value if device else 'auto'}): {details}"
            )

        return resolved

    # ---------------------------
    # STRICT population for DROPDOWNS
    # ---------------------------
    def populate_dropdown_open_fields(
        self,
        semantic_name: TextRole,
        element_info: ElementInfo,
        device: Optional[Device] = None,
        raise_on_missing: bool = True
    ) -> Dict[str, Any]:
        """
        STRICT resolver for dropdown elements:
        - Handles dropdown_font-family|font-weight property
        - Uses text role semantic names from self.pack.text
        - If any requested field can't be resolved, raise with details.
        """
        rv = (self.pack.text or {}).get(semantic_name)
        node = self._pick_node(rv, device)
        if not node:
            if raise_on_missing:
                raise RuntimeError(
                    f"No computed-style node found for text role '{semantic_name.value}' "
                    f"(device={device.value if device else 'auto'})."
                )
            else:
                logger.info(f"No computed-style node found for text role '{semantic_name.value}' "
                      f"(device={device.value if device else 'auto'}). Using body text as fallback.")
                rv = (self.pack.text or {}).get(TextRole.BODY_TEXT)
                node = self._pick_node(rv, device)

        resolved: Dict[str, Any] = {}
        missing: Dict[str, str] = {}

        for prop in element_info.properties:
            name = prop.property_field_name
            ptype = _coerce_field_type(prop.styles_info.property_field_type if prop.styles_info else None)

            value: Optional[str] = None

            if ptype == PropertyFieldType.CSS_PROPERTY:
                # Handle dropdown_font-family|font-weight
                if name == "dropdown_font-family|font-weight":
                    fam = self._from_css(node, "font-family")
                    weight = self._from_css(node, "font-weight")
                    if fam and weight:
                        fam_clean = fam.split(",")[0].strip().strip('"').strip("'")
                        value = f"{fam_clean}|{weight}"
                    else:
                        missing[name] = "font-family and/or font-weight not found in computed styles"
                else:
                    # Generic CSS property (strip dropdown_ prefix if present)
                    css_prop_name = name.replace("dropdown_", "") if name.startswith("dropdown_") else name
                    value = self._from_css(node, css_prop_name)                    
                    missing[name] = f"Dropdown css property not supported: Found CSS '{css_prop_name}' with value '{value}' in computed styles"
            else:
                missing[name] = f"unsupported field type '{prop.styles_info.property_field_type if prop.styles_info else None}' for dropdown extraction"

            if value is not None:
                resolved[name] = value

        if missing and raise_on_missing:
            details = "; ".join(f"{k}: {v}" for k, v in missing.items())
            raise RuntimeError(
                f"populate_dropdown_open_fields failed to resolve some fields for role '{semantic_name.value}' "
                f"(device={device.value if device else 'auto'}): {details}"
            )

        return resolved

    
    # ---------------------------
    # STRICT population for BUTTONS
    # ---------------------------
    def populate_button_open_fields(
        self,
        semantic_name: ButtonVariant,
        element_info: ElementInfo,
        device: Optional[Device] = None
    ) -> Dict[str, Any]:
        """
        Strict-ish resolver for buttons with practical fallbacks:
        - href → "#" when missing
        - border-* shorthands synthesized from 4 sides when present
        - hover props are optional (omit if not present)
        - aria_label optional (omit if not present)
        - everything else: read directly from computed styles or raise if required prop not resolvable
        """
        rv = (self.pack.button or {}).get(semantic_name)
        node = self._pick_node(rv, device)
        if not node:
            raise RuntimeError(
                f"No computed-style node found for button '{semantic_name.value}' "
                f"(device={device.value if device else 'auto'})."
            )

        css = node.all_computed_styles or {}
        resolved: Dict[str, Any] = {}
        missing: Dict[str, str] = {}

        # Hover keys should be treated as OPTIONAL (omit if absent)
        SOFT_HOVER_KEYS = {
            "background-color:hover",
            "color:hover",
            "border-color:hover",
            "border-style:hover",
            "border-width:hover",
        }

        for prop in element_info.properties:
            name = prop.property_field_name
            ptype = _coerce_field_type(prop.styles_info.property_field_type if prop.styles_info else None)

            value: Optional[str] = None

            if ptype == PropertyFieldType.CONTENT:
                if name == "text-content":
                    txt = (node.element_text_content or "").strip() if node.element_text_content else ""
                    # Optional: if not present, omit rather than fail (content often set by copy later)
                    if txt:
                        # Clean the content by removing HTML attributes and wrapping in <p> tags for Shopify rich text
                        value = self._clean_text_content_for_shopify(node.element_text_content)
                    # else omit silently
                else:
                    # Unknown content field; omit
                    pass

            elif ptype == PropertyFieldType.HTML_ATTRIBUTE:
                if name == "href":
                    value = _attr_from_html(node.element, "href") or "#"
                elif name in ("aria_label", "aria-label"):
                    # optional: include only if present
                    value = _attr_from_html(node.element, "aria-label") or None
                else:
                    # unknown html attr; omit
                    pass

            elif ptype == PropertyFieldType.CSS_PROPERTY:
                if name == "font-family|font-weight":
                    value = self._resolve_combined_font_family_weight(node) or None

                elif name == "border-radius":
                    corners = _four_corners_radius(css)  # only base (no hover)
                    if corners:
                        value = _collapse_box(corners)
                    else:
                        # If not all corners present, try single shorthand directly
                        value = _from_css(node, "border-radius")  # may be None

                elif name == "border-color":
                    sides = _four_sides_from_css(css, "border-color")
                    if sides:
                        value = _collapse_box(sides)
                    else:
                        value = _from_css(node, "border-color")

                elif name == "border-style":
                    sides = _four_sides_from_css(css, "border-style")
                    if sides:
                        value = _collapse_box(sides)
                    else:
                        value = _from_css(node, "border-style")

                elif name == "border-width":
                    sides = _four_sides_from_css(css, "border-width")
                    if sides:
                        value = _collapse_box(sides)
                    else:
                        value = _from_css(node, "border-width")

                else:
                    # generic direct read, e.g.: color, background-color, font-size, min-width,
                    # padding-*, margin-*, text-decoration, line-height, letter-spacing, etc.
                    value = _from_css(node, name)
                
                if prop.styles_info.property_value_unit is not None:
                    if prop.styles_info.property_value_unit == 'px':
                        if value.endswith('px'):
                            value = value[:-2]
                        else:
                            pass
                    else:
                        assert False, "Property value unit is not supported"

                # For non-hover CSS properties: if truly missing, mark as missing
                if value is None and not name.endswith(":hover"):
                    missing[name] = f"CSS '{name}' not found/synthesizable from computed styles"

            elif ptype == PropertyFieldType.CSS_PROPERTY_HOVER:
                # Hover is OPTIONAL: include only if present
                value = _from_css(node, name)
                # Do NOT add to missing if absent

            else:
                # Other field types not supported here; just omit
                pass

            if value is not None:
                resolved[name] = value

        # After soft handling, reduce missing set:
        # - remove any hover keys that slipped in
        missing = {k: v for k, v in missing.items() if k not in SOFT_HOVER_KEYS and not k.endswith(":hover") and k not in ("aria_label", "aria-label")}

        # 'href' is never missing now because we default to "#"
        # If you still want to hard fail when some *non-hover* CSS is absent, keep this check:
        if missing:
            details = "; ".join(f"{k}: {v}" for k, v in missing.items())
            raise RuntimeError(
                f"populate_button_open_fields failed for '{semantic_name.value}' "
                f"(device={device.value if device else 'auto'}): {details}"
            )

        return resolved

    # ---------------------------
    # Palette-specific functions
    # ---------------------------
    
    def get_background_color_palette(self) -> ColorPaletteInputModel:
        """
        Get background color palette as ColorPaletteInputModel.
        
        Returns:
            ColorPaletteInputModel with BACKGROUND_COLORS palette
        """
        bg_colors = self.get_list_of_background_colors(return_label=True)
        color_choices = [PaletteColorChoices(label=label, color=color) for label, color in bg_colors]
        color_palette = ColorPalette(color_palette=color_choices)
        return ColorPaletteInputModel(color_palette_type_mapping={PaletteTypeEnum.BACKGROUND_COLORS: color_palette})
    
    def get_text_color_palette(self) -> ColorPaletteInputModel:
        """
        Get text color palette as ColorPaletteInputModel.
        
        Returns:
            ColorPaletteInputModel with TEXT_COLORS palette
        """
        text_colors = self.list_text_font_colors(return_label=True)
        color_choices = [PaletteColorChoices(label=label, color=color) for label, color in text_colors]
        color_palette = ColorPalette(color_palette=color_choices)
        return ColorPaletteInputModel(color_palette_type_mapping={PaletteTypeEnum.TEXT_COLORS: color_palette})
    
    def get_button_color_palette(self, device: Optional[Device] = None) -> ColorPaletteInputModel:
        """
        Get button color palette as ColorPaletteInputModel.
        
        Args:
            device: Optional device filter (desktop/mobile)
            
        Returns:
            ColorPaletteInputModel with BUTTON_COLORS palette
        """
        button_colors = self.list_button_backgrounds(device=device, return_label=True)
        color_choices = [PaletteColorChoices(label=label, color=color) for label, color in button_colors]
        color_palette = ColorPalette(color_palette=color_choices)
        return ColorPaletteInputModel(color_palette_type_mapping={PaletteTypeEnum.BUTTON_COLORS: color_palette})
    
    def get_aux_color_palette(self) -> ColorPaletteInputModel:
        """
        Get auxiliary color palette as ColorPaletteInputModel.
        
        Returns:
            ColorPaletteInputModel with ICON_COLORS and STAR_COLORS palettes
        """
        icon_colors = self.list_icon_colors(return_label=True)
        media_border_colors = self.list_media_border_colors(return_label=True)
        star_colors = self.list_star_colors(return_label=True)
        
        # Create separate palettes for each type
        icon_color_choices = [PaletteColorChoices(label=label, color=color) for label, color in icon_colors]
        icon_palette = ColorPalette(color_palette=icon_color_choices)
        
        star_color_choices = [PaletteColorChoices(label=label, color=color) for label, color in star_colors]
        star_palette = ColorPalette(color_palette=star_color_choices)
        
        # Combine media border colors with icon colors since they're both auxiliary elements
        media_border_color_choices = [PaletteColorChoices(label=label, color=color) for label, color in media_border_colors]
        media_border_color_palette = ColorPalette(color_palette=media_border_color_choices)
        
        return ColorPaletteInputModel(color_palette_type_mapping={
            PaletteTypeEnum.ICON_COLORS: icon_palette,
            PaletteTypeEnum.STAR_COLORS: star_palette,
            PaletteTypeEnum.BORDER_COLORS: media_border_color_palette
        })

    def get_brand_url(self) -> str:
        """
        Get the brand URL.
        
        Returns:
            Brand URL
        """
        return self.pack.brand_url

    def get_hex_from_background_color_enum(self, color_enum_value: str) -> Optional[str]:
        """
        Get hex color value from a background color enum value.
        
        Args:
            color_enum_value: The background color enum value as string (e.g., "primary_background")
            
        Returns:
            Hex color string or None if not found
        """
        palette = getattr(self.pack, "palette", None) or BrandPalette()
        color_value = (palette.background_colors or {}).get(color_enum_value)
        
        if color_value:
            if hasattr(color_value, 'base') and color_value.base:
                return color_value.base  # This is the hex value
            elif isinstance(color_value, str):
                return color_value  # Direct hex string
        return None

    def get_hex_from_text_color_enum(self, color_enum_value: str) -> Optional[str]:
        """
        Get hex color value from a text color enum value.
        
        Args:
            color_enum_value: The text color enum value as string (e.g., "primary_text")
            
        Returns:
            Hex color string or None if not found
        """
        palette = getattr(self.pack, "palette", None) or BrandPalette()
        color_value = (palette.dominant or {}).get(color_enum_value)
        
        if color_value:
            if hasattr(color_value, 'base') and color_value.base:
                return color_value.base  # This is the hex value
            elif isinstance(color_value, str):
                return color_value  # Direct hex string
        return None

    def get_hex_from_button_color_enum(self, color_enum_value: str, device: Optional[Device] = None) -> Optional[str]:
        """
        Get hex color value from a button color enum value.
        
        Args:
            color_enum_value: The button color enum value as string (e.g., "primary_button")
            device: Optional device filter (desktop/mobile)
            
        Returns:
            Hex color string or None if not found
        """
        # Find the button variant that matches the enum value
        for variant, rv in (self.pack.button or {}).items():
            if variant.value == color_enum_value:
                node = self._pick_node(rv, device)
                if node:
                    cv = self._button_background_from_node(node)
                    if cv and cv.base:
                        return cv.base
        return None

    def get_hex_from_aux_color_enum(self, color_enum_value: str) -> Optional[str]:
        """
        Get hex color value from an auxiliary color enum value.
        
        Args:
            color_enum_value: The aux color enum value as string (e.g., "special_element_color_1")
            
        Returns:
            Hex color string or None if not found
        """
        palette = getattr(self.pack, "palette", None) or BrandPalette()
        color_value = (palette.aux or {}).get(color_enum_value)
        
        if color_value:
            if hasattr(color_value, 'base') and color_value.base:
                return color_value.base  # This is the hex value
            elif isinstance(color_value, str):
                return color_value  # Direct hex string
        return None