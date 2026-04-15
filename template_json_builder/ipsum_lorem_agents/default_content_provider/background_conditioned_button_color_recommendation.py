from typing import Dict, List
from template_json_builder.models.autopop_dataclasses.prompt_spec.brand_palette import PaletteTypeEnum, ColorPaletteInputModel, ButtonVariant
from template_json_builder.models.autopop_dataclasses.prompt_spec.prompt_dataclasses import BackgroundConditionedButtonColorAutopopSectionInputModel, BackgroundConditionedButtonColorOutputModel, BackgroundConditionedButtonColorOutput, ModuleElement, ModuleElementWithOutput
from template_json_builder.ipsum_lorem_agents.default_content_provider.utils.color_utils import norm_hex, hex_to_rgb
import random


def srgb_to_lin(u: float) -> float:
    return u/12.92 if u <= 0.04045 else ((u+0.055)/1.055) ** 2.4


def rel_luminance(hex_color: str) -> float:
    r, g, b = hex_to_rgb(hex_color)
    R = srgb_to_lin(r/255.0)
    G = srgb_to_lin(g/255.0)
    B = srgb_to_lin(b/255.0)
    return 0.2126*R + 0.7152*G + 0.0722*B


def contrast_ratio(a_hex: str, b_hex: str) -> float:
    La, Lb = rel_luminance(a_hex), rel_luminance(b_hex)
    L1, L2 = (La, Lb) if La >= Lb else (Lb, La)
    return (L1 + 0.05) / (L2 + 0.05)


def extract_button_swatches_strict(palette_input: ColorPaletteInputModel) -> Dict[ButtonVariant, str]:
    """
    Strict mapping: labels are expected to match ButtonVariant enum values exactly.
    Asserts that all required button variants exist in the palette.
    """
    out: Dict[ButtonVariant, str] = {}
    
    btn_palette = palette_input.color_palette_type_mapping.get(PaletteTypeEnum.BUTTON_COLORS)
    if not btn_palette:
        raise ValueError("Button colors palette not found in brand palette")
    
    # Extract all available button variants from palette
    for item in btn_palette.color_palette:
        label = item.label
        hexv = norm_hex(item.color)
        if not hexv:
            continue
        try:
            variant = ButtonVariant(label)  # exact match to enum value
            out[variant] = hexv
        except ValueError:
            # ignore labels that don't match enum exactly
            pass
    
    # Assert that all required button variants are present
    required_variants = [ButtonVariant.LIGHT, ButtonVariant.DARK, ButtonVariant.ADD_TO_CART]
    missing_variants = [v for v in required_variants if v not in out]
    
    if missing_variants:
        raise ValueError(f"Missing required button variants in palette: {[v.value for v in missing_variants]}. "
                        f"Available variants: {[v.value for v in out.keys()]}")
    
    return out

def autopopulate_button_variants_for_backgrounds(
    inp: BackgroundConditionedButtonColorAutopopSectionInputModel,
    mode: str = "parent_contrast"  # "parent_contrast" or "random_element"
) -> BackgroundConditionedButtonColorOutputModel:
    """
    For each background container entry, choose the ButtonVariant.
    
    Modes:
    - "parent_contrast": Choose based on highest WCAG contrast vs container background (all children inherit)
    - "random_element": Randomly assign to each element individually (uses section_elements_override)
    """
    swatches = extract_button_swatches_strict(inp.possible_button_colors)
    
    # Generate container-level outputs (for parent_contrast mode or as fallback)
    outputs: List[BackgroundConditionedButtonColorOutput] = []
    for entry in inp.button_background_containers:
        bg_hex = norm_hex(entry.background_container_color_hex)
        assert bg_hex, f"Invalid background color hex: {entry.background_container_color_hex}"
        # pick the variant with highest contrast vs background
        best_variant = None
        best_score = -1.0
        for variant, hexv in swatches.items():
            score = contrast_ratio(bg_hex, hexv)
            if score > best_score:
                best_score = score
                best_variant = variant
        outputs.append(
            BackgroundConditionedButtonColorOutput(
                section_index=entry.section_index,
                background_container_element_id=entry.background_container_element_id,
                background_container_block_type=entry.background_container_block_type,
                button_color_type=best_variant or ButtonVariant.DARK,
            )
        )
    
    # Handle random_element mode
    section_elements_override = {}
    if mode == "random_element" and hasattr(inp, 'section_elements') and inp.section_elements:
        available_variants = list(swatches.keys())
        for section_id, elements in inp.section_elements.items():
            overrides = []
            for element in elements:
                # Randomly pick a button variant
                random_variant = random.choice(available_variants)
                
                # Create ModuleElementWithOutput instance
                overrides.append(
                    ModuleElementWithOutput(
                        element=element if isinstance(element, ModuleElement) else ModuleElement(**element),
                        output={"button_color_type": random_variant.value}
                    )
                )
            
            section_elements_override[section_id] = overrides
    
    return BackgroundConditionedButtonColorOutputModel(
        buttons=outputs,
        section_elements_override=section_elements_override
    )
