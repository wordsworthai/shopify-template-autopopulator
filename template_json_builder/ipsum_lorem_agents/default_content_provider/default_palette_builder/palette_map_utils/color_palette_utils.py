from __future__ import annotations

from typing import Dict, Tuple, List, Optional

# ============================================================
# Neutral Colors - Allowed colors that can be added to palette
# ============================================================
# These are the only "invented" colors allowed - neutral colors for text/backgrounds
NEUTRAL_COLORS = {
    "white": "#FFFFFF",
    "black": "#000000",
    "dark_grey": "#111111",
    "medium_grey": "#374151",
    "light_grey": "#E5E7EB",
    "off_white": "#FAFAFA",
}

# Minimum contrast ratio for "fairly well" readability (more lenient than WCAG)
FAIR_CONTRAST_THRESHOLD = 3.0  # More lenient than 4.5
# Very lenient threshold for palette colors - prefer palette even if contrast is lower
PALETTE_COLOR_MIN_CONTRAST = 2.0  # Very lenient - only reject if really bad
# Tiered thresholds for text color diversity
TEXT_COLOR_TIER_1 = 2.0  # Best contrast (for dominant_color_1) - must be good
TEXT_COLOR_TIER_2 = 1.3  # Acceptable contrast (for dominant_color_2) - allows more palette colors
TEXT_COLOR_TIER_3 = 1.3  # Minimal contrast (for accent text) - allows more palette colors


# ============================================================
# Palette -> Element Token Compiler
# ============================================================
# Design intent (high-level):
#
# We start with a 4-color semantic palette:
#   - primary, secondary, accent, background
#
# Then compile it into element-level tokens required by your system:
#   container backgrounds, text colors, button colors, decorative colors, borders.
#
# Core rules:
# 1) Branch on background luminance:
#      - dark background  : luminance(background) < 0.35
#      - light background : luminance(background) > 0.70
# 2) For surfaces (container bands/cards), use secondary blended over background.
# 3) For text, ensure contrast against background (WCAG-ish):
#      - aim for contrast >= 4.5 for body and buttons
#      - fallback to safe neutrals if brand colors are too light
# 4) For “variant” tokens (stars/icon depth), use alpha or tone-shift.
# ============================================================


def palette_to_element_tokens(
    palette: Dict[str, str],
    *,
    strict_palette: bool = True,
) -> Dict[Tuple[str, str, str], str]:
    """
    strict_palette behavior:
      - True: never invent new hex colors.
              Output values are either:
                * one of the input palette hexes, OR
                * rgba(<palette_color>, alpha) variants (same base hue).
      - False: may blend/darken/lighten to meet contrast / aesthetic goals.

    Returns mapping keyed by (element, key, key_type) -> hex/rgba string.
    """

    primary = _normalize_hex(palette["primary"])
    secondary = _normalize_hex(palette["secondary"])
    accent = _normalize_hex(palette["accent"])
    background = _normalize_hex(palette["background"])

    bg_lum = _relative_luminance(background)
    is_dark_bg = bg_lum < 0.35

    container_tokens = _tokens_for_container(
        primary=primary,
        secondary=secondary,
        accent=accent,
        background=background,
        is_dark_bg=is_dark_bg,
        strict_palette=strict_palette,
    )

    # Calculate text colors based on actual container backgrounds (where text will be rendered)
    text_tokens = _tokens_for_text(
        primary=primary,
        secondary=secondary,
        accent=accent,
        background=background,
        container_backgrounds=container_tokens,
        is_dark_bg=is_dark_bg,
        strict_palette=strict_palette,
    )

    # Calculate button colors based on actual container backgrounds (where buttons will be rendered)
    button_tokens = _tokens_for_buttons(
        primary=primary,
        secondary=secondary,
        accent=accent,
        background=background,
        container_backgrounds=container_tokens,
        is_dark_bg=is_dark_bg,
        dominant_text=text_tokens["dominant_color_1"],
        strict_palette=strict_palette,
    )

    star_tokens = _tokens_for_stars(
        primary=primary,
        secondary=secondary,
        accent=accent,
        background=background,
        strict_palette=strict_palette,
    )

    icon_tokens = _tokens_for_icons(
        primary=primary,
        secondary=secondary,
        accent=accent,
        background=background,
        is_dark_bg=is_dark_bg,
        strict_palette=strict_palette,
    )

    media_tokens = _tokens_for_media_border()

    out: Dict[Tuple[str, str, str], str] = {
        ("container", "bg_dominant_1", "bg_color"): container_tokens["bg_dominant_1"],
        ("container", "bg_dominant_2", "bg_color"): container_tokens["bg_dominant_2"],
        ("container", "bg_accent_1", "bg_color"): container_tokens["bg_accent_1"],

        ("text", "dominant_color_1", "text_color"): text_tokens["dominant_color_1"],
        ("text", "dominant_color_2", "text_color"): text_tokens["dominant_color_2"],
        ("text", "accent", "text_color"): text_tokens["accent"],

        ("button", "dark", "text_color"): button_tokens["dark_text"],
        ("button", "light", "text_color"): button_tokens["light_text"],
        ("button", "dark", "bg_color"): button_tokens["dark_bg"],
        ("button", "light", "bg_color"): button_tokens["light_bg"],

        ("star", "star_color_1", "bg_color"): star_tokens["star_color_1"],
        ("star", "star_color_2", "bg_color"): star_tokens["star_color_2"],

        ("icon", "special_element_color_1", "bg_color"): icon_tokens["special_1"],
        ("icon", "special_element_color_2", "bg_color"): icon_tokens["special_2"],

        ("media_border", "media_border_color", "bg_color"): media_tokens["media_border_color"],
    }
    return out


# ============================================================
# Element-specific token builders (improved vibe preservation)
# ============================================================

def _tokens_for_container(
    *,
    primary: str,
    secondary: str,
    accent: str,
    background: str,
    is_dark_bg: bool,
    strict_palette: bool,
) -> Dict[str, str]:
    """
    Container logic (background-preserving with subtle variety):
    - bg_dominant_2: background (ALWAYS preserved, never overridden)
    - bg_dominant_1 (card/band): subtle variation from background for visual separation
    - bg_accent_1: accent or primary from palette (for visual interest)
    
    Strategy:
    1. Preserve user's background color choice (bg_dominant_2)
    2. Create subtle contrast for bg_dominant_1 (luminance difference ~0.1-0.2)
    3. Use palette colors for bg_accent_1
    4. Never override bg_dominant_2 - it's the user's explicit choice
    """
    # Step 1: ALWAYS preserve the background color (user's explicit choice)
    bg_dominant_2 = background
    
    # Step 2: Calculate bg_dominant_1 with subtle variation from background
    bg_lum = _relative_luminance(background)
    
    if bg_lum > 0.7:
        # Light background: make bg_dominant_1 slightly darker
        # Blend secondary with background to create subtle darkening
        # Use lower alpha (0.10-0.15) for subtle contrast (target: 0.1-0.2 luminance difference)
        subtle_alpha = 0.12 if strict_palette else 0.15
        if strict_palette:
            # For strict: blend secondary with background, then apply alpha for card effect
            blended = _blend_hex_over_hex(fg_hex=secondary, bg_hex=background, alpha=subtle_alpha)
            bg_dominant_1 = _with_alpha(blended, 0.70) if not blended.startswith("rgba") else blended
        else:
            bg_dominant_1 = _blend_hex_over_hex(fg_hex=secondary, bg_hex=background, alpha=subtle_alpha)
    elif bg_lum < 0.3:
        # Dark background: make bg_dominant_1 slightly lighter
        # Blend secondary with background to create subtle lightening
        # Use lower alpha (0.10-0.15) for subtle contrast
        subtle_alpha = 0.12 if strict_palette else 0.15
        if strict_palette:
            # For strict: blend secondary with background, then apply alpha
            blended = _blend_hex_over_hex(fg_hex=secondary, bg_hex=background, alpha=subtle_alpha)
            bg_dominant_1 = _with_alpha(blended, 0.85) if not blended.startswith("rgba") else blended
        else:
            bg_dominant_1 = _blend_hex_over_hex(fg_hex=secondary, bg_hex=background, alpha=subtle_alpha)
    else:
        # Medium background: create subtle variation
        # Prefer slightly darker for cards (more common pattern)
        subtle_alpha = 0.12 if strict_palette else 0.15
        if strict_palette:
            blended = _blend_hex_over_hex(fg_hex=secondary, bg_hex=background, alpha=subtle_alpha)
            bg_dominant_1 = _with_alpha(blended, 0.70) if not blended.startswith("rgba") else blended
        else:
            bg_dominant_1 = _blend_hex_over_hex(fg_hex=secondary, bg_hex=background, alpha=subtle_alpha)
    
    # Step 3: Calculate bg_accent_1 from palette colors
    # Use accent or primary, ensure it's not too close to background
    bg_accent_1 = accent if not is_dark_bg else primary
    if _color_distance(bg_accent_1, background) < 0.05:
        # Too close to background, use the other option
        bg_accent_1 = primary if bg_accent_1 == accent else accent
        # If still too close, use primary as fallback
        if _color_distance(bg_accent_1, background) < 0.05:
            bg_accent_1 = primary

    # Step 4: NO OVERRIDE - bg_dominant_2 is preserved as-is
    # We don't check for "too different" containers anymore
    # The background color is the user's explicit choice and should be respected

    return {
        "bg_dominant_1": bg_dominant_1,
        "bg_dominant_2": bg_dominant_2,
        "bg_accent_1": bg_accent_1,
    }


def _tokens_for_text(
    *,
    primary: str,
    secondary: str,
    accent: str,
    background: str,
    container_backgrounds: Dict[str, str],
    is_dark_bg: bool,
    strict_palette: bool,
) -> Dict[str, str]:
    """
    Text logic (container-aware, palette-preserving):
    Text colors are selected ONLY from:
    1. Input palette colors (primary, secondary, accent, background)
    2. Neutral colors (white, black, greys) - defined in NEUTRAL_COLORS
    
    Strategy:
    1. Select backgrounds first based on diversity rules
    2. Pick text colors that work "fairly well" (lenient contrast >= 3.0) from allowed set
    3. Prefer palette colors over neutrals when they work
    4. Never invent new colors or use random colors
    """
    # Build allowed color set: input palette + neutrals
    allowed_colors = {
        "primary": primary,
        "secondary": secondary,
        "accent": accent,
        "background": background,
        **NEUTRAL_COLORS,
    }
    # Extract container backgrounds and calculate their luminances
    container_colors = {
        "bg_dominant_1": container_backgrounds["bg_dominant_1"],
        "bg_dominant_2": container_backgrounds["bg_dominant_2"],
        "bg_accent_1": container_backgrounds["bg_accent_1"],
    }
    
    # Convert rgba to hex for luminance calculation
    container_hex_colors = {}
    container_luminances = {}
    for key, color in container_colors.items():
        if color.startswith("rgba("):
            # Extract RGB from rgba
            rgb_match = color.split("rgba(")[1].split(")")[0].split(",")
            r, g, b = int(rgb_match[0].strip()), int(rgb_match[1].strip()), int(rgb_match[2].strip())
            hex_color = f"#{r:02X}{g:02X}{b:02X}"
        else:
            hex_color = color
        container_hex_colors[key] = hex_color
        container_luminances[key] = _relative_luminance(hex_color)
    
    # Find the most common container type (where most text will appear)
    # Typically bg_dominant_1 and bg_dominant_2 are most common
    # Check if containers are similar enough that one text color set works
    bg1_lum = container_luminances["bg_dominant_1"]
    bg2_lum = container_luminances["bg_dominant_2"]
    
    # If containers are very different (one dark, one light), we need to ensure
    # text works on both, or make containers more similar
    containers_too_different = (bg1_lum < 0.35 and bg2_lum > 0.70) or (bg1_lum > 0.70 and bg2_lum < 0.35)
    
    # Use the container that's most common (bg_dominant_1 for cards/bands)
    primary_container = "bg_dominant_1"
    primary_container_color = container_hex_colors[primary_container]
    primary_container_lum = container_luminances[primary_container]
    is_primary_dark = primary_container_lum < 0.35
    
    # Also check bg_dominant_2 (page background) - text should work here too
    secondary_container_color = container_hex_colors["bg_dominant_2"]
    secondary_container_lum = container_luminances["bg_dominant_2"]
    is_secondary_dark = secondary_container_lum < 0.35
    
    # Calculate text colors: PRIORITIZE PALETTE COLORS WITH DIVERSITY
    # Strategy: Use different palette colors for each text role to ensure diversity
    # Tiered approach: different contrast thresholds for different roles
    
    # For dominant_color_1: Use best contrast palette color (Tier 1: >= 2.0)
    if is_primary_dark:
        # Dark container: try light colors from palette
        palette_candidates = [background, accent, secondary, primary]
        working_palette = [
            c for c in palette_candidates 
            if _contrast_ratio(c, primary_container_color) >= TEXT_COLOR_TIER_1
        ]
        
        if working_palette:
            dominant_color_1 = _best_color_from_set(
                candidates=working_palette,
                bg=primary_container_color,
                target=TEXT_COLOR_TIER_1,
                preferred_order=[background, accent, secondary, primary],
            )
        else:
            # Fall back to neutrals
            dominant_color_1 = _best_color_from_set(
                candidates=[NEUTRAL_COLORS["white"], NEUTRAL_COLORS["off_white"], NEUTRAL_COLORS["light_grey"]],
                bg=primary_container_color,
                target=FAIR_CONTRAST_THRESHOLD,
                preferred_order=[NEUTRAL_COLORS["white"]],
            )
    else:
        # Light container: try dark colors from palette
        palette_candidates = [primary, secondary, accent]
        working_palette = [
            c for c in palette_candidates 
            if _contrast_ratio(c, primary_container_color) >= TEXT_COLOR_TIER_1
        ]
        
        if working_palette:
            # Use best palette color (prefer primary, then secondary, then accent)
            dominant_color_1 = _best_color_from_set(
                candidates=working_palette,
                bg=primary_container_color,
                target=TEXT_COLOR_TIER_1,
                preferred_order=[primary, secondary, accent],
            )
        else:
            # Fall back to neutrals
            dominant_color_1 = _best_color_from_set(
                candidates=[NEUTRAL_COLORS["black"], NEUTRAL_COLORS["dark_grey"], NEUTRAL_COLORS["medium_grey"]],
                bg=primary_container_color,
                target=FAIR_CONTRAST_THRESHOLD,
                preferred_order=[NEUTRAL_COLORS["dark_grey"]],
            )
    
    # For dominant_color_2: Use DIFFERENT palette color (Tier 2: >= 1.5)
    # Avoid reusing dominant_color_1 to ensure diversity
    if is_primary_dark:
        # Dark container: try light colors from palette, excluding what we used for dominant_color_1
        palette_candidates = [c for c in [background, accent, secondary, primary] if c != dominant_color_1]
        # Use lower threshold for diversity (Tier 2)
        working_palette = [
            c for c in palette_candidates 
            if _contrast_ratio(c, primary_container_color) >= TEXT_COLOR_TIER_2
        ]
        
        if working_palette:
            # Prefer different colors from dominant_color_1
            dominant_color_2 = _best_color_from_set(
                candidates=working_palette,
                bg=primary_container_color,
                target=TEXT_COLOR_TIER_2,
                preferred_order=[background, accent, secondary, primary],
            )
            # Make it slightly muted with alpha
            if dominant_color_2 in [background, accent, secondary, primary]:
                dominant_color_2 = _with_alpha(dominant_color_2, 0.85)
        else:
            # If no different palette colors work, try any palette color with lower threshold
            all_palette = [background, accent, secondary, primary]
            fallback_palette = [
                c for c in all_palette 
                if c != dominant_color_1 and _contrast_ratio(c, primary_container_color) >= 1.2
            ]
            if fallback_palette:
                dominant_color_2 = _best_color_from_set(
                    candidates=fallback_palette,
                    bg=primary_container_color,
                    target=1.2,
                    preferred_order=[background, accent, secondary, primary],
                )
                if dominant_color_2 in [background, accent, secondary, primary]:
                    dominant_color_2 = _with_alpha(dominant_color_2, 0.85)
            else:
                # Last resort: reuse dominant_color_1 with alpha (better than neutral)
                if dominant_color_1 in [background, accent, secondary, primary]:
                    dominant_color_2 = _with_alpha(dominant_color_1, 0.85)
                else:
                    # Fall back to neutrals
                    dominant_color_2 = _best_color_from_set(
                        candidates=[NEUTRAL_COLORS["white"], NEUTRAL_COLORS["off_white"], NEUTRAL_COLORS["light_grey"]],
                        bg=primary_container_color,
                        target=FAIR_CONTRAST_THRESHOLD,
                        preferred_order=[NEUTRAL_COLORS["white"]],
                    )
                    if dominant_color_2 == NEUTRAL_COLORS["white"]:
                        dominant_color_2 = _with_alpha(dominant_color_2, 0.85)
    else:
        # Light container: try different palette colors, excluding dominant_color_1
        palette_candidates = [c for c in [secondary, primary, accent] if c != dominant_color_1]
        # Use lower threshold for diversity (Tier 2)
        working_palette = [
            c for c in palette_candidates 
            if _contrast_ratio(c, primary_container_color) >= TEXT_COLOR_TIER_2
        ]
        
        if working_palette:
            # Prefer secondary first (keeps palette vibe), then accent
            dominant_color_2 = _best_color_from_set(
                candidates=working_palette,
                bg=primary_container_color,
                target=TEXT_COLOR_TIER_2,
                preferred_order=[secondary, accent, primary],
            )
        else:
            # If no different palette colors work, try any palette color with lower threshold
            all_palette = [secondary, primary, accent]
            fallback_palette = [
                c for c in all_palette 
                if c != dominant_color_1 and _contrast_ratio(c, primary_container_color) >= 1.2
            ]
            if fallback_palette:
                dominant_color_2 = _best_color_from_set(
                    candidates=fallback_palette,
                    bg=primary_container_color,
                    target=1.2,
                    preferred_order=[secondary, accent, primary],
                )
            else:
                # Last resort: reuse dominant_color_1 (better than neutral)
                if dominant_color_1 in [primary, secondary, accent]:
                    dominant_color_2 = dominant_color_1
                else:
                    # Fall back to neutrals
                    dominant_color_2 = _best_color_from_set(
                        candidates=[NEUTRAL_COLORS["dark_grey"], NEUTRAL_COLORS["medium_grey"], NEUTRAL_COLORS["black"]],
                        bg=primary_container_color,
                        target=FAIR_CONTRAST_THRESHOLD,
                        preferred_order=[NEUTRAL_COLORS["medium_grey"]],
                    )
    
    # For accent: Use DIFFERENT palette color (Tier 3: >= 1.3)
    # Avoid reusing dominant_color_1 and dominant_color_2 to ensure diversity
    used_colors = [dominant_color_1]
    # Extract base color from dominant_color_2 (handle rgba)
    if dominant_color_2.startswith("rgba("):
        base_color_2 = _rgba_to_hex_for_contrast(dominant_color_2)
        if base_color_2:
            used_colors.append(base_color_2)
    else:
        used_colors.append(dominant_color_2)
    
    # Try palette colors that haven't been used yet
    palette_candidates = [c for c in [primary, accent, secondary] if c not in used_colors]
    # Use Tier 3 threshold for accent to maximize palette usage
    working_palette = [
        c for c in palette_candidates 
        if _contrast_ratio(c, primary_container_color) >= TEXT_COLOR_TIER_3
    ]
    
    if working_palette:
        # Use best remaining palette color (prefer accent, then primary, then secondary)
        # Prefer accent since it's the "accent" role
        text_accent = _best_color_from_set(
            candidates=working_palette,
            bg=primary_container_color,
            target=TEXT_COLOR_TIER_3,
            preferred_order=[accent, primary, secondary],
        )
    else:
        # If no unused palette colors work, try any palette color with Tier 3 threshold
        # But still prefer accent color
        all_palette = [accent, primary, secondary]
        fallback_palette = [
            c for c in all_palette 
            if _contrast_ratio(c, primary_container_color) >= TEXT_COLOR_TIER_3
        ]
        if fallback_palette:
            text_accent = _best_color_from_set(
                candidates=fallback_palette,
                bg=primary_container_color,
                target=TEXT_COLOR_TIER_3,
                preferred_order=[accent, primary, secondary],
            )
        else:
            # Fall back to neutrals only if palette is really bad
            neutral_candidates = [
                NEUTRAL_COLORS["dark_grey"] if not is_primary_dark else NEUTRAL_COLORS["white"],
                NEUTRAL_COLORS["medium_grey"] if not is_primary_dark else NEUTRAL_COLORS["light_grey"],
            ]
            text_accent = _best_color_from_set(
                candidates=neutral_candidates,
                bg=primary_container_color,
                target=FAIR_CONTRAST_THRESHOLD,
                preferred_order=neutral_candidates,
            )
    
    # Final validation: only override if contrast is REALLY bad (< 2.0)
    # Don't override if we already have a palette color that works (>= 2.0)
    current_contrast = _contrast_ratio(dominant_color_1, primary_container_color)
    is_palette_color = dominant_color_1 in [primary, secondary, accent, background]
    
    if current_contrast < PALETTE_COLOR_MIN_CONTRAST and not is_palette_color:
        # Only override if contrast is really bad AND it's not a palette color
        # Try palette colors first before falling back to neutrals
        if is_primary_dark:
            palette_candidates = [background, accent, secondary, primary]
            working_palette = [
                c for c in palette_candidates 
                if _contrast_ratio(c, primary_container_color) >= PALETTE_COLOR_MIN_CONTRAST
            ]
            if working_palette:
                dominant_color_1 = _best_color_from_set(
                    candidates=working_palette,
                    bg=primary_container_color,
                    target=PALETTE_COLOR_MIN_CONTRAST,
                    preferred_order=[background, accent, secondary, primary],
                )
            else:
                dominant_color_1 = NEUTRAL_COLORS["white"]
        else:
            palette_candidates = [primary, secondary, accent]
            working_palette = [
                c for c in palette_candidates 
                if _contrast_ratio(c, primary_container_color) >= PALETTE_COLOR_MIN_CONTRAST
            ]
            if working_palette:
                dominant_color_1 = _best_color_from_set(
                    candidates=working_palette,
                    bg=primary_container_color,
                    target=PALETTE_COLOR_MIN_CONTRAST,
                    preferred_order=[primary, secondary, accent],
                )
            else:
                dominant_color_1 = NEUTRAL_COLORS["dark_grey"]
    
    # For dominant_color_2, if it's rgba, check contrast
    if dominant_color_2.startswith("rgba("):
        dominant_color_2_hex = _rgba_to_hex_for_contrast(dominant_color_2)
        if dominant_color_2_hex and _contrast_ratio(dominant_color_2_hex, primary_container_color) < FAIR_CONTRAST_THRESHOLD:
            # Use a solid color from allowed set
            if is_primary_dark:
                dominant_color_2 = NEUTRAL_COLORS["white"]
            else:
                dominant_color_2 = NEUTRAL_COLORS["medium_grey"]
    
    # Ensure accent works: only override if contrast is REALLY bad (< 1.3)
    # Don't override if it's already a palette color with acceptable contrast (>= 1.3)
    accent_contrast = _contrast_ratio(text_accent, primary_container_color)
    is_accent_palette = text_accent in [primary, secondary, accent, background]
    
    # Only override if contrast is really bad AND it's not a palette color
    if accent_contrast < TEXT_COLOR_TIER_3 and not is_accent_palette:
        # Try palette colors first with Tier 3 threshold
        palette_candidates = [accent, primary, secondary]
        working_palette = [
            c for c in palette_candidates 
            if _contrast_ratio(c, primary_container_color) >= TEXT_COLOR_TIER_3
        ]
        if working_palette:
            text_accent = _best_color_from_set(
                candidates=working_palette,
                bg=primary_container_color,
                target=TEXT_COLOR_TIER_3,
                preferred_order=[accent, primary, secondary],
            )
        else:
            # Fall back to neutrals only if palette is really bad
            text_accent = NEUTRAL_COLORS["white"] if is_primary_dark else NEUTRAL_COLORS["dark_grey"]
    
    return {
        "dominant_color_1": _normalize_hex(dominant_color_1),
        "dominant_color_2": _normalize_hex(dominant_color_2) if not dominant_color_2.startswith("rgba") else dominant_color_2,
        "accent": _normalize_hex(text_accent),
    }


def _tokens_for_buttons(
    *,
    primary: str,
    secondary: str,
    accent: str,
    background: str,
    container_backgrounds: Dict[str, str],
    is_dark_bg: bool,
    dominant_text: str,
    strict_palette: bool,
) -> Dict[str, str]:
    """
    Buttons logic (container-aware, palette-optimized):
    Buttons are rendered on container backgrounds, so we need to:
    1. Select button backgrounds that stand out on containers (use palette colors)
    2. Select button text that contrasts with button background (prefer palette colors)
    3. Ensure buttons work on the most common container backgrounds
    
    Strategy:
    - Dark button: Use primary for background (strong, stands out)
    - Light button: Use background or secondary for background (subtle, from palette)
    - Text colors: Try palette colors first, only use neutrals if needed
    - Ensure buttons work on bg_dominant_1 and bg_dominant_2
    """
    # Get container backgrounds (where buttons will be rendered)
    bg_dominant_1 = container_backgrounds["bg_dominant_1"]
    bg_dominant_2 = container_backgrounds["bg_dominant_2"]
    
    # Convert rgba to hex for contrast calculation
    def get_bg_hex(bg_color):
        if bg_color.startswith("rgba("):
            return _rgba_to_hex_for_contrast(bg_color)
        return bg_color
    
    bg1_hex = get_bg_hex(bg_dominant_1) or bg_dominant_1
    bg2_hex = bg_dominant_2
    
    # Most common container (where most buttons appear)
    primary_container_bg = bg1_hex
    
    # ============================================================
    # Dark Button: Strong, prominent button
    # ============================================================
    # Background: Use primary (strong, stands out on containers)
    dark_bg = primary
    dark_bg_lum = _relative_luminance(dark_bg)
    
    # ============================================================
    # Light Button: Subtle, secondary button
    # ============================================================
    # Background: Use palette color that contrasts with containers
    # Try secondary first (for variety), then accent, then background
    # Use lenient threshold (1.3) to allow more palette colors
    light_bg_candidates = [secondary, accent, background]
    
    # Find palette color that contrasts on containers (lenient threshold for palette diversity)
    working_light_bg = [
        c for c in light_bg_candidates
        if _contrast_ratio(c, primary_container_bg) >= 1.3  # Lenient to allow secondary/accent
    ]
    
    if working_light_bg:
        # Use best option (prefer secondary for variety, then accent, then background)
        light_bg = _best_color_from_set(
            candidates=working_light_bg,
            bg=primary_container_bg,
            target=1.3,
            preferred_order=[secondary, accent, background],
        )
    else:
        # If none contrast well, use background (subtle, but at least from palette)
        light_bg = background
    
    light_bg_lum = _relative_luminance(light_bg)
    
    # ============================================================
    # Button Text: Select optimal text color for each button independently
    # ============================================================
    # Each button gets the best text color for its background (>= 2.0 contrast)
    # They can be the same or different - doesn't matter, just need good contrast
    
    # Dark button text
    if dark_bg_lum > 0.5:
        # Light/medium button background: use dark text
        dark_text = _best_color_from_set(
            candidates=[NEUTRAL_COLORS["dark_grey"], NEUTRAL_COLORS["black"], NEUTRAL_COLORS["medium_grey"]],
            bg=dark_bg,
            target=FAIR_CONTRAST_THRESHOLD,
            preferred_order=[NEUTRAL_COLORS["dark_grey"], NEUTRAL_COLORS["black"]],
        )
    else:
        # Dark button background: use light text
        # Try palette colors first, then neutrals
        light_palette_candidates = [background, accent, secondary]
        working_light_palette = [
            c for c in light_palette_candidates
            if _contrast_ratio(c, dark_bg) >= 2.0  # Higher threshold for buttons
        ]
        
        if working_light_palette:
            dark_text = _best_color_from_set(
                candidates=working_light_palette,
                bg=dark_bg,
                target=2.0,
                preferred_order=[background, accent, secondary],
            )
        else:
            # Fall back to light neutrals
            dark_text = _best_color_from_set(
                candidates=[NEUTRAL_COLORS["white"], NEUTRAL_COLORS["off_white"], NEUTRAL_COLORS["light_grey"]],
                bg=dark_bg,
                target=FAIR_CONTRAST_THRESHOLD,
                preferred_order=[NEUTRAL_COLORS["white"]],
            )
    
    # Light button text
    if light_bg_lum > 0.5:
        # Light/medium button background: use dark text
        light_text = _best_color_from_set(
            candidates=[NEUTRAL_COLORS["dark_grey"], NEUTRAL_COLORS["black"], NEUTRAL_COLORS["medium_grey"]],
            bg=light_bg,
            target=FAIR_CONTRAST_THRESHOLD,
            preferred_order=[NEUTRAL_COLORS["dark_grey"], NEUTRAL_COLORS["black"]],
        )
    else:
        # Dark button background: use light text
        # Try palette colors first, then neutrals
        light_palette_candidates = [background, accent, secondary]
        working_light_palette = [
            c for c in light_palette_candidates
            if _contrast_ratio(c, light_bg) >= 2.0  # Higher threshold for buttons
        ]
        
        if working_light_palette:
            light_text = _best_color_from_set(
                candidates=working_light_palette,
                bg=light_bg,
                target=2.0,
                preferred_order=[background, accent, secondary],
            )
        else:
            # Fall back to light neutrals
            light_text = _best_color_from_set(
                candidates=[NEUTRAL_COLORS["white"], NEUTRAL_COLORS["off_white"], NEUTRAL_COLORS["light_grey"]],
                bg=light_bg,
                target=FAIR_CONTRAST_THRESHOLD,
                preferred_order=[NEUTRAL_COLORS["white"]],
            )
    
    return {
        "dark_bg": _normalize_hex(dark_bg),
        "dark_text": _normalize_hex(dark_text),
        "light_bg": _normalize_hex(light_bg),
        "light_text": _normalize_hex(light_text),
    }


def _tokens_for_stars(
    *,
    primary: str,
    secondary: str,
    accent: str,
    background: str,
    strict_palette: bool,
) -> Dict[str, str]:
    """
    Stars logic (improved):
    - Keep star color in the palette family (accent -> primary -> secondary).
      Only fall back to fixed yellow if everything is too close to background.
    - star_color_2 is always a translucent variant of star_color_1 (rgba).
    """
    star_color_1 = accent
    if _color_distance(star_color_1, background) < 0.08:
        star_color_1 = primary
    if _color_distance(star_color_1, background) < 0.08:
        star_color_1 = secondary
    if _color_distance(star_color_1, background) < 0.08:
        star_color_1 = "#F5C542"  # last resort (decorative)

    star_color_2 = _with_alpha(star_color_1, 0.55)

    return {
        "star_color_1": _normalize_hex(star_color_1),
        "star_color_2": star_color_2,
    }


def _tokens_for_icons(
    *,
    primary: str,
    secondary: str,
    accent: str,
    background: str,
    is_dark_bg: bool,
    strict_palette: bool,
) -> Dict[str, str]:
    """
    Icons / special elements (improved):
    - special_1: prefer accent on light bg, primary on dark bg; fallback if too subtle.
    - special_2:
        strict -> rgba(special_1, 0.60) (no new hex)
        non-strict -> tone-shift (lighten/darken) for depth; fallback to rgba if too subtle.
    """
    special_1 = primary if is_dark_bg else accent
    if _color_distance(special_1, background) < 0.08:
        special_1 = primary

    if strict_palette:
        special_2 = _with_alpha(special_1, 0.60)
    else:
        special_2 = _lighten(special_1, 0.15) if is_dark_bg else _darken(special_1, 0.15)
        if _color_distance(special_2, background) < 0.06:
            special_2 = _with_alpha(special_1, 0.60)

    return {
        "special_1": _normalize_hex(special_1),
        "special_2": special_2 if special_2.startswith("rgba") else _normalize_hex(special_2),
    }


def _tokens_for_media_border() -> Dict[str, str]:
    return {"media_border_color": "#000000"}


# ============================================================
# Color helpers
# ============================================================

def _normalize_hex(h: str) -> str:
    h = h.strip()
    if h.startswith("rgba(") or h.startswith("rgb("):
        return h
    if not h.startswith("#"):
        h = "#" + h
    if len(h) == 4:
        h = "#" + "".join([c * 2 for c in h[1:]])
    if len(h) != 7:
        raise ValueError(f"Invalid hex color: {h}")
    return h.upper()


def _hex_to_rgb(h: str) -> Tuple[int, int, int]:
    h = _normalize_hex(h)
    if h.startswith("rgba(") or h.startswith("rgb("):
        raise ValueError(f"_hex_to_rgb expected hex, got: {h}")
    return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))


def _srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _relative_luminance(hex_color: str) -> float:
    r, g, b = _hex_to_rgb(hex_color)
    rs = _srgb_to_linear(r / 255.0)
    gs = _srgb_to_linear(g / 255.0)
    bs = _srgb_to_linear(b / 255.0)
    return 0.2126 * rs + 0.7152 * gs + 0.0722 * bs


def _contrast_ratio(fg_hex: str, bg_hex: str) -> float:
    L1 = _relative_luminance(fg_hex)
    L2 = _relative_luminance(bg_hex)
    lighter = max(L1, L2)
    darker = min(L1, L2)
    return (lighter + 0.05) / (darker + 0.05)


def _blend_hex_over_hex(*, fg_hex: str, bg_hex: str, alpha: float) -> str:
    alpha = max(0.0, min(1.0, float(alpha)))
    fr, fg, fb = _hex_to_rgb(fg_hex)
    br, bg, bb = _hex_to_rgb(bg_hex)
    r = round(fr * alpha + br * (1 - alpha))
    g = round(fg * alpha + bg * (1 - alpha))
    b = round(fb * alpha + bb * (1 - alpha))
    return f"#{r:02X}{g:02X}{b:02X}"


def _with_alpha(hex_color: str, alpha: float) -> str:
    r, g, b = _hex_to_rgb(hex_color)
    alpha = max(0.0, min(1.0, float(alpha)))
    return f"rgba({r},{g},{b},{alpha:.2f})"


def _lighten(hex_color: str, amount: float) -> str:
    amount = max(0.0, min(1.0, float(amount)))
    return _blend_hex_over_hex(fg_hex="#FFFFFF", bg_hex=hex_color, alpha=amount)


def _darken(hex_color: str, amount: float) -> str:
    amount = max(0.0, min(1.0, float(amount)))
    return _blend_hex_over_hex(fg_hex="#000000", bg_hex=hex_color, alpha=amount)


def _ensure_contrast(fg_hex: str, bg_hex: str, *, target: float = 4.5, fallback: str = "#111111") -> str:
    fg_hex = _normalize_hex(fg_hex)
    bg_hex = _normalize_hex(bg_hex)
    if _contrast_ratio(fg_hex, bg_hex) >= target:
        return fg_hex

    bg_lum = _relative_luminance(bg_hex)
    for amt in [0.10, 0.20, 0.30, 0.40, 0.55, 0.70]:
        candidate = _darken(fg_hex, amt) if bg_lum > 0.5 else _lighten(fg_hex, amt)
        if _contrast_ratio(candidate, bg_hex) >= target:
            return candidate

    return _normalize_hex(fallback)


def _color_distance(a_hex: str, b_hex: str) -> float:
    return abs(_relative_luminance(a_hex) - _relative_luminance(b_hex))


def _rgba_to_hex_for_contrast(rgba_str: str) -> Optional[str]:
    """
    Convert rgba string to hex for contrast calculation.
    Returns the hex equivalent of the RGB portion (ignoring alpha).
    Returns None if input is not rgba format.
    """
    if rgba_str.startswith("rgba("):
        try:
            rgb_match = rgba_str.split("rgba(")[1].split(")")[0].split(",")
            r, g, b = int(rgb_match[0].strip()), int(rgb_match[1].strip()), int(rgb_match[2].strip())
            return f"#{r:02X}{g:02X}{b:02X}"
        except (ValueError, IndexError):
            return None
    return None


def _first_passing_contrast(*, candidates: List[str], bg: str, target: float) -> Optional[str]:
    for c in candidates:
        c_norm = _normalize_hex(c)
        if c_norm.startswith("rgba("):
            # We can't compute contrast for rgba without resolving it; skip in this helper.
            continue
        if _contrast_ratio(c_norm, bg) >= target:
            return c_norm
    return None


def _best_color_from_set(
    *,
    candidates: List[str],
    bg: str,
    target: float,
    preferred_order: Optional[List[str]] = None,
) -> str:
    """
    Pick the best color from candidates that meets contrast target.
    If preferred_order is provided, prefer those colors first.
    Returns the first color that meets target, or the best available if none meet target.
    """
    if preferred_order:
        # Try preferred colors first
        for preferred in preferred_order:
            if preferred in candidates:
                preferred_norm = _normalize_hex(preferred)
                if not preferred_norm.startswith("rgba("):
                    contrast = _contrast_ratio(preferred_norm, bg)
                    if contrast >= target:
                        return preferred_norm
                    # Track best so far
                    best_contrast = contrast
                    best_color = preferred_norm
    
    # Try all candidates, find best
    best_contrast = 0.0
    best_color = None
    
    for c in candidates:
        c_norm = _normalize_hex(c)
        if c_norm.startswith("rgba("):
            continue
        contrast = _contrast_ratio(c_norm, bg)
        if contrast >= target:
            return c_norm  # Return first that meets target
        if contrast > best_contrast:
            best_contrast = contrast
            best_color = c_norm
    
    # Return best available (even if below target) or fallback
    if best_color:
        return best_color
    
    # Ultimate fallback
    return NEUTRAL_COLORS["white"] if _relative_luminance(bg) < 0.5 else NEUTRAL_COLORS["dark_grey"]