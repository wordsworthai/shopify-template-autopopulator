from typing import Dict, List, Optional, Tuple
from collections import defaultdict
from template_json_builder.models.autopop_dataclasses.prompt_spec.brand_palette import PaletteTypeEnum, ColorPaletteInputModel
from template_json_builder.models.autopop_dataclasses.prompt_spec.prompt_dataclasses import BackgroundColorAutopopInputModel, BackgroundColorAutopopOutputModel, BackgroundColorAutopopSectionInformationEntry, BackgroundColorAutopopSectionBackgroundColor
from template_json_builder.ipsum_lorem_agents.default_content_provider.utils.color_utils import norm_hex as _norm_hex


def extract_background_colors_from_palette(brand_palette: ColorPaletteInputModel) -> Dict[str, str]:
    """
    Extract background colors from the brand palette.
    Returns a dictionary mapping color names to hex values.
    Asserts that required background colors exist.
    """
    background_colors = {}
    
    bg_palette = brand_palette.color_palette_type_mapping.get(PaletteTypeEnum.BACKGROUND_COLORS)
    if not bg_palette:
        raise ValueError("Background colors palette not found in brand palette")
    
    for item in bg_palette.color_palette:
        label = item.label
        hexv = _norm_hex(item.color)
        if hexv:
            background_colors[label] = hexv
    
    # Assert that required background colors exist
    required_colors = ["bg_dominant_1", "bg_dominant_2"]
    missing_colors = [c for c in required_colors if c not in background_colors]
    
    if missing_colors:
        raise ValueError(f"Missing required background colors in palette: {missing_colors}. "
                        f"Available colors: {list(background_colors.keys())}")
    
    return background_colors


def _get_background_color_by_name(background_colors: Dict[str, str], color_name: str) -> str:
    """
    Get a background color by name from the palette.
    Asserts that the color exists.
    """
    if color_name not in background_colors:
        raise ValueError(f"Background color '{color_name}' not found in palette. "
                        f"Available colors: {list(background_colors.keys())}")
    
    return background_colors[color_name]



def _slug(s: str) -> str:
    import re
    return re.sub(r"[^a-z0-9]+", "_", s.strip().lower()).strip("_")


def _is_outer(parent_element_id: Optional[str]) -> bool:
    if parent_element_id is None:
        return True
    val = str(parent_element_id).strip().lower()
    return val in ("", "n/a", "na", "none", "null")


def _inner_color_for_parent(parent_hex: str, background_colors: Dict[str, str]) -> str:
    """
    Determine inner container color based on parent background color.
    Uses palette-based colors and asserts they exist.
    """
    p = (parent_hex or "").upper()
    
    # Get palette colors - these will assert if they don't exist
    white_color = _get_background_color_by_name(background_colors, "bg_dominant_1")
    gray_50_color = _get_background_color_by_name(background_colors, "bg_dominant_2")
    
    # Try to get accent color, but it's optional
    gray_100_color = background_colors.get("bg_accent_1")
    if not gray_100_color:
        # If no accent color, use a lighter version of dominant_2
        gray_100_color = _get_background_color_by_name(background_colors, "bg_dominant_2")
    
    # Check if parent matches dominant colors
    if p == white_color.upper():
        return gray_100_color
    
    if p == gray_50_color.upper():
        return white_color
    
    # Luminance heuristic for other colors
    if len(p) == 7:
        r = int(p[1:3],16); g = int(p[3:5],16); b = int(p[5:7],16)
        lum = 0.2126*r + 0.7152*g + 0.0722*b
    else:
        lum = 255  # default treat as light
    
    return white_color if lum < 140 else gray_100_color


def _resolve_background_palette_colors(brand_palette: ColorPaletteInputModel) -> Tuple[str, str, Optional[str]]:
    """
    Extract background colors from the brand palette.
    Returns (dominant_1, dominant_2, accent) colors.
    Asserts that required colors exist.
    """
    background_colors = extract_background_colors_from_palette(brand_palette)
    
    # Get the main background colors - these will assert if they don't exist
    bd1 = _get_background_color_by_name(background_colors, "bg_dominant_1")
    bd2 = _get_background_color_by_name(background_colors, "bg_dominant_2")
    acc = background_colors.get("bg_accent_1")  # Optional accent color
    
    return bd1, bd2, acc


def autopopulate_section_backgrounds(
    inp: BackgroundColorAutopopInputModel,
) -> BackgroundColorAutopopOutputModel:
    outer_even, outer_odd, _accent = _resolve_background_palette_colors(inp.brand_palette)
    
    # Extract all background colors for palette-based inner color selection
    background_colors = extract_background_colors_from_palette(inp.brand_palette)

    # group by section
    by_section: Dict[str, List[BackgroundColorAutopopSectionInformationEntry]] = defaultdict(list)
    for entry in inp.section_information:
        by_section[entry.section_id].append(entry)

    mappings: List[BackgroundColorAutopopSectionBackgroundColor] = []

    for section_id, entries in by_section.items():
        section_index = min(e.section_index for e in entries)
        outer_bg = outer_even if (section_index % 2 == 0) else outer_odd

        assigned: Dict[str, str] = {}
        # 1) outer containers
        for e in entries:
            if _is_outer(e.parent_element_id):
                assigned[e.element_id] = outer_bg

        # 2) inner containers
        pending = [e for e in entries if e.element_id not in assigned]
        guard = 0
        while pending and guard < 10000:
            guard += 1
            progressed = False
            next_pending = []
            for e in pending:
                pid = e.parent_element_id
                if pid in assigned:
                    assigned[e.element_id] = _inner_color_for_parent(assigned[pid], background_colors)
                    progressed = True
                else:
                    next_pending.append(e)
            if not progressed:
                # assign fallback based on section outer
                for e in next_pending:
                    assigned[e.element_id] = _inner_color_for_parent(outer_bg, background_colors)
                break
            pending = next_pending

        # emit
        for e in entries:
            mappings.append(
                BackgroundColorAutopopSectionBackgroundColor(
                    section_id=section_id,
                    element_id=e.element_id,
                    block_type=(e.block_type or "wwai_base_settings"),
                    background_color_hex=assigned.get(e.element_id, outer_bg),
                )
            )

    return BackgroundColorAutopopOutputModel(mappings=mappings)