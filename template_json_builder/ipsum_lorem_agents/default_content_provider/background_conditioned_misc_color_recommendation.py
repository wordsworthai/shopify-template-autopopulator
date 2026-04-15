from typing import Dict, List, Optional
from template_json_builder.models.autopop_dataclasses.prompt_spec.brand_palette import PaletteTypeEnum, ColorPaletteInputModel, AuxColorRole
from template_json_builder.models.autopop_dataclasses.prompt_spec.prompt_dataclasses import BackgroundConditionedMiscElementAutopopSectionInputModel, BackgroundConditionedMiscElementOutputModel, BackgroundConditionedMiscElementOutput, ModuleElement, ModuleElementWithOutput
from template_json_builder.ipsum_lorem_agents.default_content_provider.background_conditioned_button_color_recommendation import contrast_ratio
from template_json_builder.ipsum_lorem_agents.default_content_provider.utils.color_utils import norm_hex
import random


# ---------- extract swatches strictly by AuxColorRole labels ----------
def extract_misc_swatches_strict(palette_input: ColorPaletteInputModel) -> Dict[AuxColorRole, str]:
    """
    Collects swatches across STAR_COLORS, ICON_COLORS, BORDER_COLORS.
    Labels are expected to match AuxColorRole values exactly.
    Asserts that all required auxiliary color roles exist in the palette.
    """
    out: Dict[AuxColorRole, str] = {}
    m = palette_input.color_palette_type_mapping or {}

    for t in (PaletteTypeEnum.STAR_COLORS, PaletteTypeEnum.ICON_COLORS, PaletteTypeEnum.BORDER_COLORS):
        pal = m.get(t)
        if not pal or not pal.color_palette:
            continue
        for item in pal.color_palette:
            try:
                role = AuxColorRole(item.label)  # exact match
                hx = norm_hex(item.color)
                if hx:
                    out[role] = hx
            except ValueError:
                # ignore non-matching labels
                pass
    
    # Assert that minimum required auxiliary color roles are present
    # At least one star color and one special/border color should be available
    has_star_color = any(role in out for role in [AuxColorRole.STAR_COLOR_1, AuxColorRole.STAR_COLOR_2])
    has_special_color = any(role in out for role in [AuxColorRole.SPECIAL_1, AuxColorRole.SPECIAL_2, AuxColorRole.MEDIA_BORDER])
    
    if not has_star_color:
        raise ValueError(f"Missing required star color roles in palette. Available roles: {[r.value for r in out.keys()]}")
    
    if not has_special_color:
        raise ValueError(f"Missing required special/border color roles in palette. Available roles: {[r.value for r in out.keys()]}")
    
    return out

def _choose_best_by_contrast(background_hex: str, candidates: Dict[AuxColorRole, str], prefer: List[AuxColorRole]) -> Optional[AuxColorRole]:
    """
    From 'candidates' pick the AuxColorRole that yields the highest contrast vs background_hex,
    but only among roles that appear in 'prefer' (order doesn't matter; it's just a filter).
    Returns None if no preferred roles are available.
    """
    bg = norm_hex(background_hex)
    if not bg:
        return None
    best_role = None
    best_score = -1.0
    for r in prefer:
        if r in candidates:
            c_hex = candidates[r]
            score = contrast_ratio(bg, c_hex)
            if score > best_score:
                best_score = score
                best_role = r
    return best_role

def autopopulate_misc_variants_for_backgrounds(
    inp: BackgroundConditionedMiscElementAutopopSectionInputModel,
    mode: str = "parent_contrast"  # "parent_contrast" or "random_element"
) -> BackgroundConditionedMiscElementOutputModel:
    """
    For each background container, choose auxiliary color roles (star, icon, media_border).
    
    Modes:
    - "parent_contrast": Choose based on highest WCAG contrast vs container background (all children inherit)
    - "random_element": Randomly assign to each element individually (uses section_elements_override)
    
    In case of parent contrast
    For each background container:
      - star_color_type: choose between STAR_COLOR_1 / STAR_COLOR_2 by contrast
      - icon_color_type: prefer SPECIAL_1 / SPECIAL_2; if they don't exist, fallback to STAR_COLOR_1 / STAR_COLOR_2
      - media_border_color_type: choose MEDIA_BORDER if present; if multiple border roles existed, pick highest contrast;
                                 otherwise fallback to STAR_COLOR_1/2 by contrast, else MEDIA_BORDER as default label.


    """
    swatches = extract_misc_swatches_strict(inp.misc_color_sheet)
    
    # Generate container-level outputs (for parent_contrast mode or as fallback)
    outputs: List[BackgroundConditionedMiscElementOutput] = []

    for entry in inp.misc_element_background_containers:
        bg_hex = norm_hex(entry.background_container_color_hex)
        assert bg_hex, f"Invalid background color hex: {entry.background_container_color_hex}"

        # STAR: prefer STAR_COLOR_1/2
        star = _choose_best_by_contrast(
            bg_hex, swatches, [AuxColorRole.STAR_COLOR_1, AuxColorRole.STAR_COLOR_2]
        )
        # ICON: prefer SPECIAL_1/2; fallback to STAR_COLOR_1/2
        icon = _choose_best_by_contrast(
            bg_hex, swatches, [AuxColorRole.SPECIAL_1, AuxColorRole.SPECIAL_2]
        )
        if icon is None:
            icon = _choose_best_by_contrast(
                bg_hex, swatches, [AuxColorRole.STAR_COLOR_1, AuxColorRole.STAR_COLOR_2]
            )

        # BORDER: prefer MEDIA_BORDER; if not found, pick star by contrast, else default MEDIA_BORDER
        if AuxColorRole.MEDIA_BORDER in swatches:
            # Only one known border role in your enum; pick it directly
            border = AuxColorRole.MEDIA_BORDER
        else:
            border = _choose_best_by_contrast(
                bg_hex, swatches, [AuxColorRole.STAR_COLOR_1, AuxColorRole.STAR_COLOR_2]
            ) or AuxColorRole.MEDIA_BORDER

        outputs.append(
            BackgroundConditionedMiscElementOutput(
                section_index=entry.section_index,
                background_container_element_id=entry.background_container_element_id,
                background_container_block_type=entry.background_container_block_type,
                star_color_type=star or AuxColorRole.STAR_COLOR_1,
                icon_color_type=icon or (star or AuxColorRole.STAR_COLOR_1),
                media_border_color_type=border,
            )
        )
    
    # Handle random_element mode
    section_elements_override = {}
    if mode == "random_element" and hasattr(inp, 'section_elements') and inp.section_elements:
        available_roles = list(swatches.keys())
        
        for section_id, elements in inp.section_elements.items():
            overrides = []
            for element in elements:
                # Extract element_type
                element_type = element.element_type if hasattr(element, 'element_type') else element.get('element_type')
                
                # Build output based on element_type - only include relevant colors
                output = {}
                
                if element_type == "star":
                    # Only generate star_color_type for star elements
                    random_star = random.choice(available_roles)
                    output["star_color_type"] = random_star.value
                
                elif element_type == "icon":
                    # Only generate icon_color_type for icon elements
                    random_icon = random.choice(available_roles)
                    output["icon_color_type"] = random_icon.value
                
                elif element_type in ["image", "video", "simple_video_autoplay_mute", "container", "outer_container", "tag_container"]:
                    # Only generate media_border_color_type for media elements
                    random_border = random.choice(available_roles)
                    output["media_border_color_type"] = random_border.value
                else:
                    assert False, f"Invalid element type: {element_type}"
                
                # Only add override if we generated output for this element type
                # Create ModuleElementWithOutput instance
                overrides.append(
                    ModuleElementWithOutput(
                        element=element if isinstance(element, ModuleElement) else ModuleElement(**element),
                        output=output
                    )
                )
            
            if overrides:  # Only add if we have overrides
                section_elements_override[section_id] = overrides

    return BackgroundConditionedMiscElementOutputModel(
        misc_elements=outputs,
        section_elements_override=section_elements_override
    )
