from typing import Dict, List
from template_json_builder.models.autopop_dataclasses.prompt_spec.brand_palette import PaletteTypeEnum, ColorPaletteInputModel, FontColorRole
from template_json_builder.models.autopop_dataclasses.prompt_spec.prompt_dataclasses import (
    BackgroundConditionedTextColorAutopopSectionInputModel,
    BackgroundConditionedTextColorOutputModel,
    BackgroundConditionedTextColorOutput,
    BackgroundConditionedInputColorOutputModel,
    ModuleElement,
    ModuleElementWithOutput,
)
from template_json_builder.ipsum_lorem_agents.default_content_provider.background_conditioned_button_color_recommendation import contrast_ratio
from template_json_builder.ipsum_lorem_agents.default_content_provider.utils.color_utils import norm_hex
import random

def extract_text_swatches_strict(palette_input: ColorPaletteInputModel) -> Dict[FontColorRole, str]:
    """
    Strict mapping: labels are expected to match FontColorRole enum values exactly.
    Asserts that all required text color roles exist in the palette.
    """
    out: Dict[FontColorRole, str] = {}
    
    txt_palette = palette_input.color_palette_type_mapping.get(PaletteTypeEnum.TEXT_COLORS)
    if not txt_palette:
        raise ValueError("Text colors palette not found in brand palette")
    
    # Extract all available text color roles from palette
    for item in txt_palette.color_palette:
        label = item.label
        hexv = norm_hex(item.color)
        if not hexv:
            continue
        try:
            role = FontColorRole(label)  # exact match to enum value
            out[role] = hexv
        except ValueError:
            # ignore labels that don't match enum exactly
            pass
    
    # Assert that all required text color roles are present
    required_roles = [FontColorRole.DOMINANT_1, FontColorRole.DOMINANT_2, FontColorRole.ACCENT]
    missing_roles = [r for r in required_roles if r not in out]
    
    if missing_roles:
        raise ValueError(f"Missing required text color roles in palette: {[r.value for r in missing_roles]}. "
                        f"Available roles: {[r.value for r in out.keys()]}")
    
    return out

def autopopulate_text_variants_for_backgrounds(
    inp: BackgroundConditionedTextColorAutopopSectionInputModel,
    mode: str = "parent_contrast"  # "parent_contrast" or "random_element"
) -> BackgroundConditionedTextColorOutputModel:
    """
    For each background container entry, choose the FontColorRole.
    
    Modes:
    - "parent_contrast": Choose based on highest WCAG contrast vs container background (all children inherit)
    - "random_element": Randomly assign to each element individually (uses section_elements_override)
    """
    swatches = extract_text_swatches_strict(inp.possible_text_colors)
    
    # Generate container-level outputs (for parent_contrast mode or as fallback)
    outputs: List[BackgroundConditionedTextColorOutput] = []
    for entry in inp.text_background_containers:
        bg_hex = norm_hex(entry.background_container_color_hex)
        assert bg_hex, f"Invalid background color hex: {entry.background_container_color_hex}"
        # rank by contrast
        best_role = None
        best_score = -1.0
        for role, hexv in swatches.items():
            score = contrast_ratio(bg_hex, hexv)
            if score > best_score:
                best_score = score
                best_role = role
        outputs.append(
            BackgroundConditionedTextColorOutput(
                section_index=entry.section_index,
                background_container_element_id=entry.background_container_element_id,
                background_container_block_type=entry.background_container_block_type,
                text_color_type=best_role or FontColorRole.DOMINANT_1,
            )
        )
    
    # Handle random_element mode
    section_elements_override = {}
    if mode == "random_element" and hasattr(inp, 'section_elements') and inp.section_elements:
        available_roles = list(swatches.keys())
        
        for section_id, elements in inp.section_elements.items():
            overrides = []
            for element in elements:                
                # Only generate text_color_type for text elements
                # Randomly pick a text color role
                random_role = random.choice(available_roles)
                
                # Create ModuleElementWithOutput instance
                overrides.append(
                    ModuleElementWithOutput(
                        element=element if isinstance(element, ModuleElement) else ModuleElement(**element),
                        output={"text_color_type": random_role.value}
                    )
                )
            
            section_elements_override[section_id] = overrides
    
    return BackgroundConditionedTextColorOutputModel(
        texts=outputs,
        section_elements_override=section_elements_override
    )


def autopopulate_input_variants_for_backgrounds(
    inp: BackgroundConditionedTextColorAutopopSectionInputModel,
    mode: str = "parent_contrast"  # "parent_contrast" or "random_element"
) -> BackgroundConditionedInputColorOutputModel:
    """
    For each background container entry, choose the FontColorRole for input elements.
    Same logic as text (input/checkbox/dropdown use font colors).
    """
    swatches = extract_text_swatches_strict(inp.possible_text_colors)

    outputs: List[BackgroundConditionedTextColorOutput] = []
    for entry in inp.text_background_containers:
        bg_hex = norm_hex(entry.background_container_color_hex)
        assert bg_hex, f"Invalid background color hex: {entry.background_container_color_hex}"
        best_role = None
        best_score = -1.0
        for role, hexv in swatches.items():
            score = contrast_ratio(bg_hex, hexv)
            if score > best_score:
                best_score = score
                best_role = role
        outputs.append(
            BackgroundConditionedTextColorOutput(
                section_index=entry.section_index,
                background_container_element_id=entry.background_container_element_id,
                background_container_block_type=entry.background_container_block_type,
                text_color_type=best_role or FontColorRole.DOMINANT_1,
            )
        )

    return BackgroundConditionedInputColorOutputModel(
        inputs=outputs,
        section_elements_override={}
    )
