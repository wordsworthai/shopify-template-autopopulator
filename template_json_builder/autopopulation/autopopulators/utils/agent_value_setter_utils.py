from template_json_builder.models.autopop_dataclasses.section_autopopulation import SectionAndBlockSettings, BlockAddress, TemplateBlockSettings
from typing import Any, Callable, List, Optional, Tuple
import re
import logging
logger = logging.getLogger(__name__)
# ---- CSS color parsing/normalization helpers --------------------------------

HEX_RE  = re.compile(r"^#([0-9A-Fa-f]{6}|[0-9A-Fa-f]{3}|[0-9A-Fa-f]{8})$")
RGB_RE  = re.compile(r"^rgba?\(\s*([0-9.]+%?)\s*[, ]\s*([0-9.]+%?)\s*[, ]\s*([0-9.]+%?)(?:\s*[,/]\s*([0-9.]+%?))?\s*\)$", re.I)
HSL_RE  = re.compile(r"^hsla?\(\s*([0-9.]+)\s*[, ]\s*([0-9.]+)%\s*[, ]\s*([0-9.]+)%(?:\s*[,/]\s*([0-9.]+%?))?\s*\)$", re.I)

def _clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))

def _pct_to_255(tok: str) -> int:
    if tok.endswith("%"):
        v = float(tok[:-1]) / 100.0
        return int(round(_clamp(v, 0, 1) * 255))
    return int(_clamp(float(tok), 0, 255))

def _parse_rgb_to_hex6(s: str) -> str:
    m = RGB_RE.match(s)
    if not m:
        raise ValueError
    r = _pct_to_255(m.group(1))
    g = _pct_to_255(m.group(2))
    b = _pct_to_255(m.group(3))
    # Alpha (m.group(4)) ignored; output is opaque #RRGGBB
    return f"#{r:02X}{g:02X}{b:02X}"

def _hsl_to_rgb(h: float, s: float, l: float) -> Tuple[int,int,int]:
    h = (h % 360.0) / 360.0
    s = _clamp(s/100.0, 0, 1)
    l = _clamp(l/100.0, 0, 1)
    if s == 0:
        r = g = b = l
    else:
        q = l + s - l*s if l >= 0.5 else l * (1 + s)
        p = 2*l - q
        def hue2rgb(p, q, t):
            if t < 0: t += 1
            if t > 1: t -= 1
            if t < 1/6: return p + (q - p) * 6 * t
            if t < 1/2: return q
            if t < 2/3: return p + (q - p) * (2/3 - t) * 6
            return p
        r = hue2rgb(p, q, h + 1/3)
        g = hue2rgb(p, q, h)
        b = hue2rgb(p, q, h - 1/3)
    return int(round(r*255)), int(round(g*255)), int(round(b*255))

def _parse_hsl_to_hex6(s: str) -> str:
    m = HSL_RE.match(s)
    if not m:
        raise ValueError
    h = float(m.group(1))
    s_ = float(m.group(2))
    l = float(m.group(3))
    r, g, b = _hsl_to_rgb(h, s_, l)
    return f"#{r:02X}{g:02X}{b:02X}"

def _norm_css_color_to_hex6(c: str) -> str:
    """
    Accepts #RGB/#RRGGBB/[#RRGGBBAA], rgb()/rgba(), hsl()/hsla().
    Returns #RRGGBB (uppercase). Alpha, if present, is ignored (assumed opaque).
    """
    if not isinstance(c, str):
        raise ValueError(f"Invalid color: {c!r}")
    s = c.strip()
    if HEX_RE.match(s):
        # normalize #RGB and #RRGGBB; ignore 8-digit alpha (drop AA)
        if len(s) == 4:   # #RGB
            s = "#" + "".join(ch*2 for ch in s[1:])
        elif len(s) == 9: # #RRGGBBAA -> #RRGGBB
            s = s[:7]
        return s.upper()
    try:
        return _parse_rgb_to_hex6(s)
    except ValueError:
        pass
    try:
        return _parse_hsl_to_hex6(s)
    except ValueError:
        pass
    raise ValueError(f"Unsupported CSS color: {c!r}")

def _maybe_normalize_css_color(value: Any) -> Any:
    """
    If `value` looks like a supported CSS color (hex/rgb(a)/hsl(a)),
    normalize to #RRGGBB; otherwise return the value unchanged.
    """
    if not isinstance(value, str):
        return value
    s = value.strip()
    if HEX_RE.match(s) or RGB_RE.match(s) or HSL_RE.match(s):
        return _norm_css_color_to_hex6(s)
    return value

# ---- generic setter ---------------------------------------------------------

def set_value_for_section_or_blocks(
    settings: "SectionAndBlockSettings",
    new_value: Any,  # Can be a single value OR Dict[int, Any] for per-block values
    *,
    transform: Optional[Callable[[Any], Any]] = None,
    validate: Optional[Callable[[Any], None]] = None,
    num_allowed_fields: int = 1,
    value_type: str = "na"
) -> "SectionAndBlockSettings":
    """
    Allowed shapes (strict):
      A) section_settings has EXACTLY one key, template_block_settings is EMPTY
         -> set that single section setting to `new_value`.
      B) section_settings is EMPTY, template_block_settings has >=1 entries,
         and EACH entry's `values` has EXACTLY one key
         -> set all those single keys to `new_value` (if single value) or per-block value (if dict).

    `new_value` can be:
      - Single value: Applied to all blocks
      - Dict[int, value]: Different value per block (block_index -> value)

    `transform` (optional): function to normalize the value.
    `validate`  (optional): function to raise if value invalid (after transform).

    Returns a NEW SectionAndBlockSettings (does not mutate input).
    """
    if not isinstance(settings, SectionAndBlockSettings):
        raise TypeError("settings must be a SectionAndBlockSettings instance")

    section_keys = list(settings.section_settings.keys())
    blocks = settings.template_block_settings or []

    # Case A: single section key, no blocks
    if len(section_keys) == num_allowed_fields and not blocks:
        # new_value must be a single value (not dict) for section settings
        if isinstance(new_value, dict):
            raise ValueError("Cannot use per-block dict for section_settings")
        
        v = transform(new_value) if transform else new_value
        if validate:
            validate(v)
        
        # We allow num_allowed_fields, so we need to set the same value for all these fields.
        section_settings = {}
        for key in section_keys:
            if value_type == "color" and settings.section_settings[key] == "transparent":
                section_settings[key] = settings.section_settings[key]
                # We dont update the color value, if original template had transparent color.
                # this is because, this element was anyways invisible in baseline
                # so making it visible, might have unexpected side effects.
                continue
            else:
                # Assign the same value for all these fields. Usually, we only have one field.
                # for input, we have border color and border color on focus, we set the same value for both.
                section_settings[key] = v
        return SectionAndBlockSettings(
            section_settings=section_settings,
            template_block_settings=[],
        )

    # Case B: no section key, one-or-more blocks
    if len(section_keys) == 0 and len(blocks) >= 1:
        new_block_settings: List[TemplateBlockSettings] = []
        
        # Check if new_value is a dict (per-block values)
        is_per_block = isinstance(new_value, dict)
        
        for b in blocks:
            if not isinstance(b, TemplateBlockSettings):
                raise TypeError("template_block_settings entries must be TemplateBlockSettings")
            value_keys = list(b.values.keys())
            if len(value_keys) != num_allowed_fields:
                raise ValueError(
                    f"Each TemplateBlockSettings.values must have exactly one key; "
                    f"found {len(value_keys)} for block_id={b.address.block_id}, Keys: {value_keys}."
                )
            k = value_keys[0]
            
            # Get value for this specific block
            if is_per_block:
                block_value = new_value[b.address.block_index]
            else:
                block_value = new_value
            
            # Transform and validate
            v = transform(block_value) if transform else block_value
            if validate:
                validate(v)
            
            block_settings = {}
            for key in value_keys:
                if value_type == "color" and b.values[key] == "transparent":
                    block_settings[key] = b.values[key]
                    # We dont update the color value, if original template had transparent color.
                    # this is because, this element was anyways invisible in baseline
                    # so making it visible, might have unexpected side effects.
                    continue
                else:
                    block_settings[key] = v
            
            new_block_settings.append(
                TemplateBlockSettings(address=b.address, values=block_settings)
            )
        return SectionAndBlockSettings(
            section_settings={},
            template_block_settings=new_block_settings,
        )

    # Otherwise invalid shape
    raise ValueError(
        "Expected either: "
        "(A) exactly one section setting and no template block settings, "
        "or (B) zero section settings and one-or-more template block settings "
        "with exactly one value key each. "
        f"Got section_keys={section_keys}, num_blocks={len(blocks)}."
    )

# ---- convenience wrappers (conditional normalization) -----------------------

def set_background_hex_for_section_or_blocks(
    settings: "SectionAndBlockSettings",
    new_hex: str,
) -> "SectionAndBlockSettings":
    """
    Sets background color for the only section key OR all single-key blocks.
    If `new_hex` is a recognized CSS color (hex/rgb(a)/hsl(a)), it is normalized to #RRGGBB;
    otherwise the value is used as-is.
    """
    return set_value_for_section_or_blocks(
        settings, 
        new_hex, 
        transform=_maybe_normalize_css_color,
        value_type="color"
    )


def set_element_background_hex_for_section_or_blocks(
    settings: "SectionAndBlockSettings",
    new_hex: str,
) -> "SectionAndBlockSettings":
    """
    Sets button background color for the only section key OR all single-key blocks.
    If `new_hex` is a recognized CSS color (hex/rgb(a)/hsl(a)), it is normalized to #RRGGBB;
    otherwise the value is used as-is.
    """
    return set_value_for_section_or_blocks(settings, new_hex, transform=_maybe_normalize_css_color)


def set_element_background_hex_for_section_or_blocks_multiple_fields(
    settings: "SectionAndBlockSettings",
    new_hex: str,
    num_allowed_fields: int = 2
) -> "SectionAndBlockSettings":
    """
    Sets color the only section key OR all single-key blocks.
    for set_element_background_hex_for_section_or_blocks, only one field is allowed.
    for this function, up to num_allowed_fields fields are allowed. We use the same hex value for all these fields.
    If `new_hex` is a recognized CSS color (hex/rgb(a)/hsl(a)), it is normalized to #RRGGBB;
    otherwise the value is used as-is.
    """
    return set_value_for_section_or_blocks(
        settings, 
        new_hex, 
        transform=_maybe_normalize_css_color,
        num_allowed_fields=num_allowed_fields
    )




from typing import List

DECOR_SUFFIXES = ("_fill", "_stroke", "_stop_fill")  # icons won't use _stop_fill

def _assert_only_decor_keys_by_suffix(keys, where: str):
    bad = [k for k in keys if not k.endswith(DECOR_SUFFIXES)]
    if bad:
        raise ValueError(
            f"{where} contains non-decor keys {bad}. "
            f"Allowed key suffixes: {DECOR_SUFFIXES}"
        )

def _is_transparent(v: str | None) -> bool:
    """Detect common transparent representations."""
    if not v:
        return False
    s = v.strip().lower()
    if s in {"transparent", "none"}:
        return True
    # rgba()/hsla() comma or modern space/slash syntax with alpha=0
    if re.search(r"(rgba|hsla)\s*\([^)]*(,|/)\s*0(?:\.0+)?\s*\)$", s):
        return True
    # 8-digit hex #RRGGBBAA where AA == 00
    if s.startswith("#") and len(s) == 9 and s.endswith("00"):
        return True
    return False


def _apply_decor_values(keys, color_value: str, transparent_value: str, base_values: dict):
    out = {}
    has_all_transparent_value = True
    for k in keys:
        if not _is_transparent(base_values[k]):
            has_all_transparent_value = False
            break
    
    for k in keys:
        if k.endswith("_stop_fill"):          # star-only
            out[k] = transparent_value
        elif k.endswith("_fill") or k.endswith("_stroke"):
            if _is_transparent(base_values[k]) and not has_all_transparent_value:
                logger.info(f"Value is transparent in base, Copying from base {k}")
                out[k] = base_values[k]
            else:
                out[k] = color_value              # star + icon
        else:
            out[k] = color_value              # safety fallback
    return out

def set_icon_or_star_colors_for_section_or_blocks(
    settings: "SectionAndBlockSettings",
    base_color: Any,  # Can be str OR Dict[int, str] for per-block values
    *,
    transparent_value: str = "transparent",
) -> "SectionAndBlockSettings":
    """
    Sets decorative colors for STAR and/or ICON keys by suffix:
      - *_fill, *_stroke  -> base_color (normalized if CSS color)
      - *_stop_fill       -> transparent_value (for star gradients)

    `base_color` can be:
      - Single str: Applied to all blocks
      - Dict[int, str]: Different color per block (block_index -> color)

    Allowed shapes (strict):
      A) section_settings has ONLY decor keys (any subset), template_block_settings is EMPTY
      B) section_settings is EMPTY, template_block_settings has >=1 entries and EACH block.values has ONLY decor keys

    Returns a NEW SectionAndBlockSettings (no mutation).
    """
    if not isinstance(settings, SectionAndBlockSettings):
        raise TypeError("settings must be a SectionAndBlockSettings instance")

    section_keys = list(settings.section_settings.keys())
    blocks = settings.template_block_settings or []
    
    # Check if base_color is a dict (per-block values)
    is_per_block = isinstance(base_color, dict)

    # Case A: section-level
    if section_keys and not blocks:
        # base_color must be a single value (not dict) for section settings
        if is_per_block:
            raise ValueError("Cannot use per-block dict for section_settings")
        
        color_norm = _maybe_normalize_css_color(base_color)
        _assert_only_decor_keys_by_suffix(section_keys, "section_settings")
        new_section = _apply_decor_values(
            section_keys, 
            color_norm, 
            transparent_value, 
            base_values = settings.section_settings
        )
        return SectionAndBlockSettings(
            section_settings=new_section,
            template_block_settings=[],
        )

    # Case B: block-level
    if not section_keys and blocks:
        new_blocks: List[TemplateBlockSettings] = []
        for b in blocks:
            if not isinstance(b, TemplateBlockSettings):
                raise TypeError("template_block_settings entries must be TemplateBlockSettings")
            value_keys = list(b.values.keys())
            if not value_keys:
                raise ValueError(f"Block {b.address.block_id} has no keys to set")
            _assert_only_decor_keys_by_suffix(value_keys, f"block {b.address.block_id} values")
            
            # Get color for this specific block
            if is_per_block:
                block_color = base_color[b.address.block_index]
            else:
                block_color = base_color
            
            color_norm = _maybe_normalize_css_color(block_color)
            new_vals = _apply_decor_values(
                value_keys, 
                color_norm, 
                transparent_value,
                base_values=b.values
            )
            new_blocks.append(TemplateBlockSettings(address=b.address, values=new_vals))
        return SectionAndBlockSettings(
            section_settings={},
            template_block_settings=new_blocks,
        )
    # Invalid shape
    raise ValueError(
        "Expected either: "
        "(A) section_settings with ONLY decor-suffix keys and no template_block_settings, "
        "or (B) empty section_settings and one-or-more template_block_settings where EACH values has ONLY decor-suffix keys. "
        f"Got section_keys={section_keys}, num_blocks={len(blocks)}."
    )


from typing import Mapping, Tuple, List

KeyTextT = Tuple[str, str, int]  # (element_id, block_type, block_index)

def _get_single_key(d: dict, where: str) -> str:
    keys = list(d.keys())
    if len(keys) != 1:
        raise ValueError(f"{where} must have exactly one key; found {len(keys)}: {keys}")
    return keys[0]


def set_content_for_section_or_blocks(
    settings: "SectionAndBlockSettings",
    element_context,
    grouped_response: Mapping[KeyTextT, str],
    *,
    base_block_type: str = "wwai_base_settings",
    value_type: str = "na",
) -> "SectionAndBlockSettings":
    """
    Populate text content into SectionAndBlockSettings using a grouped map:
      grouped_text[(element_id, block_type, block_index)] -> text

    Shapes (strict):
      A) section_settings has EXACTLY one key, template_block_settings is EMPTY
         -> uses key (element_id, block_type_or_base, -1)
      B) section_settings is EMPTY, template_block_settings has >=1 entries,
         and EACH entry's `values` has EXACTLY one key
         -> uses keys (element_id, block_type_or_base, block_index) per block

    Returns a NEW SectionAndBlockSettings (no mutation).
    """
    if not isinstance(settings, SectionAndBlockSettings):
        raise TypeError("settings must be a SectionAndBlockSettings instance")

    element_id = element_context.element_id
    block_type = element_context.block_type or base_block_type

    section_keys = list(settings.section_settings.keys())
    blocks = settings.template_block_settings or []

    # Case A: section-level single key
    if len(section_keys) == 1 and not blocks:
        setting_key = section_keys[0]
        map_key = (str(element_id), str(block_type), -1)
        if map_key not in grouped_response:
            raise KeyError(f"Missing content key for section-level {map_key}")
        val = str(grouped_response[map_key])

        # If the value type is text, and the original template had empty text, we dont overwrite it.
        # This is because, the element was anyways invisible in baseline
        # so making it visible, might have unexpected side effects.
        # Also in text render, the render does not add html element in this case.
        if value_type == "text" and settings.section_settings[setting_key] == "":
            val = settings.section_settings[setting_key]

        
        return SectionAndBlockSettings(
            section_settings={setting_key: val},
            template_block_settings=[],
        )

    # Case B: block-level list; each block has exactly one setting key
    if len(section_keys) == 0 and len(blocks) >= 1:
        new_blocks: List[TemplateBlockSettings] = []
        missing: List[KeyTextT] = []

        for index, b in enumerate(blocks):
            if not isinstance(b, TemplateBlockSettings):
                raise TypeError("template_block_settings entries must be TemplateBlockSettings")

            setting_key = _get_single_key(b.values, f"Block {b.address.block_id} values")
            idx = int(index)

            map_key = (str(element_id), str(block_type), idx)
            if map_key not in grouped_response:
                missing.append(map_key)
                continue

            if value_type == "text" and b.values[setting_key] == "":
                # If the value type is text, and the original template had empty text, we dont overwrite it.
                # This is because, the element was anyways invisible in baseline
                # so making it visible, might have unexpected side effects.
                # Also in text render, the render does not add html element in this case.
                val = b.values[setting_key]
            else:
                val = str(grouped_response[map_key])

            new_blocks.append(
                TemplateBlockSettings(address=b.address, values={setting_key: val})
            )

        if missing:
            raise KeyError(f"Missing content for block map keys: {missing}")

        return SectionAndBlockSettings(
            section_settings={},
            template_block_settings=new_blocks,
        )

    # Otherwise invalid shape
    raise ValueError(
        "Expected either: "
        "(A) exactly one section setting and no template block settings, or "
        "(B) zero section settings and one-or-more template block settings with exactly one value key each. "
        f"Got section_keys={section_keys}, num_blocks={len(blocks)}."
    )

from typing import Any, Mapping, Tuple, List

# Key type you used for grouping: (element_id, block_type, block_index)
KeyVideoT = Tuple[str, str, int]

VIDEO_SRC_SUFFIXES    = ("_src_desktop", "_src_mobile")
VIDEO_POSTER_SUFFIXES = ("_poster_desktop", "_poster_mobile")
VIDEO_SUFFIXES        = VIDEO_SRC_SUFFIXES + VIDEO_POSTER_SUFFIXES

def _assert_only_video_keys_by_suffix(keys, where: str):
    bad = [k for k in keys if not k.endswith(VIDEO_SUFFIXES)]
    if bad:
        raise ValueError(
            f"{where} contains non-video keys {bad}. "
            f"Allowed key suffixes: {VIDEO_SUFFIXES}"
        )

def _apply_video_values(keys, src_value: Any, poster_value: Any = "") -> dict:
    """
    For any keys ending with *_src_desktop / *_src_mobile -> set to src_value
    For *_poster_desktop / *_poster_mobile -> set to poster_value (default empty)
    """
    out = {}
    for k in keys:
        if k.endswith(VIDEO_SRC_SUFFIXES):
            out[k] = src_value
        elif k.endswith(VIDEO_POSTER_SUFFIXES):
            out[k] = poster_value
        else:
            # shouldn't happen if suffix validation passed; fall back to src_value
            out[k] = src_value
    return out

def _get_single_key(d: dict, where: str) -> str:
    keys = list(d.keys())
    if len(keys) != 1:
        raise ValueError(f"{where} must have exactly one key; found {len(keys)}: {keys}")
    return keys[0]

def set_video_content_for_section_or_blocks(
    settings: "SectionAndBlockSettings",
    element_context,
    grouped_response: Mapping[KeyVideoT, Any],
    *,
    base_block_type: str = "wwai_base_settings",
    poster_value: Any = "",
) -> "SectionAndBlockSettings":
    """
    Populate *video* content into SectionAndBlockSettings using a grouped map:
      grouped_response[(element_id, block_type, block_index)] -> <video payload>

    Shapes (strict):
      A) section_settings has ONLY video keys (subset of the four) and template_block_settings is EMPTY
         -> uses key (element_id, block_type_or_base, -1) and sets:
              *_src_*    -> the same grouped payload
              *_poster_* -> poster_value (default: "")
      B) section_settings is EMPTY, template_block_settings has >=1 entries, and
         EACH entry's values has ONLY video keys (subset allowed)
         -> uses keys (element_id, block_type_or_base, block_index) per block

    Returns a NEW SectionAndBlockSettings (does not mutate input).
    """
    if not isinstance(settings, SectionAndBlockSettings):
        raise TypeError("settings must be a SectionAndBlockSettings instance")

    element_id = element_context.element_id
    block_type = element_context.block_type or base_block_type

    section_keys = list(settings.section_settings.keys())
    blocks = settings.template_block_settings or []

    # Case A: section-level (ONLY video keys; can be any subset of the four)
    if section_keys and not blocks:
        _assert_only_video_keys_by_suffix(section_keys, "section_settings")
        map_key = (str(element_id), str(block_type), -1)
        if map_key not in grouped_response:
            raise KeyError(f"Missing video payload for section-level {map_key}")
        src_payload = grouped_response[map_key]
        new_section = _apply_video_values(
            section_keys, 
            src_payload, 
            poster_value = src_payload.get('preview_image', '')
        )
        return SectionAndBlockSettings(
            section_settings=new_section,
            template_block_settings=[],
        )

    # Case B: block-level list (each block ONLY video keys; subset allowed)
    if not section_keys and blocks:
        new_blocks: List[TemplateBlockSettings] = []
        missing: List[KeyVideoT] = []

        # Use enumerate to align with your earlier text setter behavior
        for index, b in enumerate(blocks):
            if not isinstance(b, TemplateBlockSettings):
                raise TypeError("template_block_settings entries must be TemplateBlockSettings")
            keys = list(b.values.keys())
            if not keys:
                raise ValueError(f"Block {b.address.block_id} has no keys to set")
            _assert_only_video_keys_by_suffix(keys, f"block {b.address.block_id} values")

            map_key = (str(element_id), str(block_type), int(index))
            if map_key not in grouped_response:
                missing.append(map_key)
                continue

            src_payload = grouped_response[map_key]
            new_vals = _apply_video_values(keys, src_payload, poster_value)
            new_blocks.append(
                TemplateBlockSettings(address=b.address, values=new_vals)
            )

        if missing:
            raise KeyError(f"Missing video payload for block map keys: {missing}")

        return SectionAndBlockSettings(
            section_settings={},
            template_block_settings=new_blocks,
        )

    # Otherwise invalid shape
    raise ValueError(
        "Expected either: "
        "(A) section_settings with ONLY video-suffix keys and no template_block_settings, "
        "or (B) empty section_settings and one-or-more template_block_settings where EACH values has ONLY video-suffix keys. "
        f"Got section_keys={section_keys}, num_blocks={len(blocks)}."
    )

from typing import Any, Mapping, Tuple, List

# Grouping key used upstream: (element_id, block_type, block_index)
KeyImageT = Tuple[str, str, int]

IMAGE_SRC_SUFFIXES = ("_src_mobile", "_src_desktop")

def _assert_only_image_keys_by_suffix(keys, where: str):
    bad = [k for k in keys if not k.endswith(IMAGE_SRC_SUFFIXES)]
    if bad:
        raise ValueError(
            f"{where} contains non-image keys {bad}. "
            f"Allowed key suffixes: {IMAGE_SRC_SUFFIXES}"
        )

def _apply_image_values(keys, image_payload: Any) -> dict:
    """
    For any keys ending with *_src_mobile / *_src_desktop -> set to the same image payload.
    """
    return {k: image_payload for k in keys}

def set_image_content_for_section_or_blocks(
    settings: "SectionAndBlockSettings",
    element_context,
    grouped_response: Mapping[KeyImageT, Any],
    *,
    base_block_type: str = "wwai_base_settings",
) -> "SectionAndBlockSettings":
    """
    Populate *image* content into SectionAndBlockSettings using a grouped map:
      grouped_response[(element_id, block_type, block_index)] -> <image payload>

    Shapes (strict):
      A) section_settings has ONLY image src keys (any subset of the two) and template_block_settings is EMPTY
         -> uses key (element_id, block_type_or_base, -1) and sets both/all src keys to the SAME payload
      B) section_settings is EMPTY, template_block_settings has >=1 entries, and
         EACH entry's values has ONLY image src keys (subset allowed)
         -> uses keys (element_id, block_type_or_base, block_index) per block

    Returns a NEW SectionAndBlockSettings (does not mutate input).
    """
    if not isinstance(settings, SectionAndBlockSettings):
        raise TypeError("settings must be a SectionAndBlockSettings instance")

    element_id = element_context.element_id
    block_type = element_context.block_type or base_block_type

    section_keys = list(settings.section_settings.keys())
    blocks = settings.template_block_settings or []

    # Case A: section-level (ONLY image src keys; subset allowed)
    if section_keys and not blocks:
        _assert_only_image_keys_by_suffix(section_keys, "section_settings")
        map_key = (str(element_id), str(block_type), -1)
        if map_key not in grouped_response:
            raise KeyError(f"Missing image payload for section-level {map_key}")
        img_payload = grouped_response[map_key]
        new_section = _apply_image_values(section_keys, img_payload)
        return SectionAndBlockSettings(
            section_settings=new_section,
            template_block_settings=[],
        )

    # Case B: block-level list (each block ONLY image src keys; subset allowed)
    if not section_keys and blocks:
        new_blocks: List[TemplateBlockSettings] = []
        missing: List[KeyImageT] = []

        for index, b in enumerate(blocks):
            if not isinstance(b, TemplateBlockSettings):
                raise TypeError("template_block_settings entries must be TemplateBlockSettings")
            keys = list(b.values.keys())
            if not keys:
                raise ValueError(f"Block {b.address.block_id} has no keys to set")
            _assert_only_image_keys_by_suffix(keys, f"block {b.address.block_id} values")

            map_key = (str(element_id), str(block_type), int(index))
            if map_key not in grouped_response:
                missing.append(map_key)
                continue

            img_payload = grouped_response[map_key]
            new_vals = _apply_image_values(keys, img_payload)
            new_blocks.append(TemplateBlockSettings(address=b.address, values=new_vals))

        if missing:
            raise KeyError(f"Missing image payload for block map keys: {missing}")

        return SectionAndBlockSettings(
            section_settings={},
            template_block_settings=new_blocks,
        )

    # Otherwise invalid shape
    raise ValueError(
        "Expected either: "
        "(A) section_settings with ONLY image-suffix keys and no template_block_settings, "
        "or (B) empty section_settings and one-or-more template_block_settings where EACH values has ONLY image-suffix keys. "
        f"Got section_keys={section_keys}, num_blocks={len(blocks)}."
    )
