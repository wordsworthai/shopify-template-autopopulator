"""
Element override versions of generator functions.
These are modified to support frontend-provided element_styles_mapping for deterministic population.
"""
from typing import Dict, Optional, Any
import random
from template_json_builder.models.autopop_dataclasses.prompt_spec.prompt_dataclasses import (
    BackgroundColorAutopopInputModel, BackgroundColorAutopopOutputModel,
    BackgroundColorAutopopSectionBackgroundColor,
    BackgroundConditionedTextColorAutopopSectionInputModel, BackgroundConditionedTextColorOutputModel,
    BackgroundConditionedButtonColorAutopopSectionInputModel, BackgroundConditionedButtonColorOutputModel,
    BackgroundConditionedMiscElementAutopopSectionInputModel, BackgroundConditionedMiscElementOutputModel,
    SectionElementSemanticNameInferenceInputModel, SectionElementSemanticNameInferenceOutputModel,
    SectionElementSemanticNameInferenceMapping,
    ModuleElement, ModuleElementWithOutput
)
from template_json_builder.ipsum_lorem_agents.default_content_provider.container_color_recommendation import extract_background_colors_from_palette
from template_json_builder.ipsum_lorem_agents.default_content_provider.background_conditioned_text_color_recommendation import extract_text_swatches_strict
from template_json_builder.ipsum_lorem_agents.default_content_provider.background_conditioned_button_color_recommendation import extract_button_swatches_strict
from template_json_builder.ipsum_lorem_agents.default_content_provider.background_conditioned_misc_color_recommendation import extract_misc_swatches_strict
from template_json_builder.ipsum_lorem_agents.default_content_provider.semantic_name_inference import NON_PRODUCT_ROLE_ORDER
from template_json_builder.models.autopop_dataclasses.prompt_spec.brand_palette import TextRole
from template_json_builder.autopopulation.autopopulators.utils.brand_palette_utils import get_brand_palette_provider_for_section
import logging
logger = logging.getLogger(__name__)

# ============================================================================
# Utility Functions
# ============================================================================

def extract_selected_key_from_property(
    element_override: Dict[str, Any], 
    property_name: str
) -> Optional[str]:
    """
    Extract selected_key from a property in element_override.
    
    Works with both 'color' and 'semantic_name' properties.
    
    Args:
        element_override: Element override dictionary
        property_name: Property name ('color' or 'semantic_name')
    
    Returns:
        selected_key string or None
    """
    if property_name in element_override:
        property_info = element_override[property_name]
        if 'selected_key' in property_info:
            return property_info['selected_key']
    return None


def map_selected_key_to_enum(
    selected_key: str, 
    available_options: list
) -> Optional[Any]:
    """
    Map a selected_key string to its corresponding enum value.
    
    Args:
        selected_key: The key to map (e.g., 'dominant_color_1', 'dark')
        available_options: List of enum options to search
    
    Returns:
        Matching enum or None
    """
    for option in available_options:
        if option.value == selected_key:
            return option
    return None


def get_frontend_value_for_element(
    element: Any,
    simplified_mapping: Dict[str, Any],
    property_name: str,
    available_options: list,
    element_id: str
) -> Optional[Any]:
    """
    Get frontend value for an element by looking up in simplified mapping.
    
    Args:
        element: Element object with block_type and element_id
        simplified_mapping: Simplified element mapping
        property_name: Property to extract ('color' or 'semantic_name')
        available_options: Available enum options
        element_id: Element ID for logging
    
    Returns:
        Matching enum value or None
    """
    if not simplified_mapping:
        return None
    
    block_type = element.block_type if hasattr(element, 'block_type') else (element.get('block_type') if isinstance(element, dict) else 'wwai_base_settings')
    if not block_type:
        block_type = "wwai_base_settings"
    
    lookup_key = f"{element_id}|{block_type}"
    
    if lookup_key not in simplified_mapping:
        return None
    
    element_override = simplified_mapping[lookup_key]
    selected_key = extract_selected_key_from_property(element_override, property_name)
    
    if not selected_key:
        return None
    
    return map_selected_key_to_enum(selected_key, available_options)


def build_misc_color_output_by_element_type(
    element_type: str,
    element_id: str,
    misc_color_from_frontend: Optional[Any],
    available_roles: list
) -> Dict[str, str]:
    """
    Build output dictionary for misc colors based on element type.
    
    Different element types need different color properties:
    - star → star_color_type
    - icon → icon_color_type
    - image/video/container → media_border_color_type
    
    Args:
        element_type: Type of element (star, icon, image, etc.)
        element_id: Element ID for logging
        misc_color_from_frontend: Frontend-provided color or None
        available_roles: Available color roles for random fallback
    
    Returns:
        Dictionary with appropriate color type key
    
    Raises:
        AssertionError: If element_type is not supported
    """
    output = {}
    
    if element_type == "star":
        # Only generate star_color_type for star elements
        if misc_color_from_frontend:
            star_color = misc_color_from_frontend
        else:
            star_color = random.choice(available_roles)
            # logger.info(f"      🎲 Using RANDOM star color for {element_id}: {star_color.value}")
        output["star_color_type"] = star_color.value
    
    elif element_type == "icon":
        # Only generate icon_color_type for icon elements
        if misc_color_from_frontend:
            icon_color = misc_color_from_frontend
        else:
            icon_color = random.choice(available_roles)
            # logger.info(f"      🎲 Using RANDOM icon color for {element_id}: {icon_color.value}")
        output["icon_color_type"] = icon_color.value
    
    elif element_type in ["image", "video", "simple_video_autoplay_mute", "container", "outer_container", "tag_container"]:
        # Only generate media_border_color_type for media elements
        if misc_color_from_frontend:
            border_color = misc_color_from_frontend
        else:
            border_color = random.choice(available_roles)
            # logger.info(f"      🎲 Using RANDOM border color for {element_id}: {border_color.value}")
        output["media_border_color_type"] = border_color.value
    else:
        assert False, f"Invalid element type: {element_type}"
    
    return output


def get_section_overrides_from_frontend(
    section_id: str, 
    element_styles_mapping: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Get section-level element overrides from frontend mapping.
    
    Handles section_id normalization by removing 'template--' prefix if present.
    
    Args:
        section_id: Section ID (may have 'template--' prefix)
        element_styles_mapping: Frontend element styles mapping keyed by section_id
    
    Returns:
        Dictionary of element overrides for this section
    """
    # Remove 'template--' prefix from section_id for lookup
    section_id_to_lookup = section_id
    if section_id.startswith('template--'):
        section_id_to_lookup = section_id.split('--')[-1]
    
    # Get section-level overrides from frontend
    return element_styles_mapping.get(section_id_to_lookup, {})


def create_simplified_element_mapping(section_element_overrides_frontend: Dict[str, Any]) -> Dict[str, Any]:
    """
    Create a simplified mapping from element_id|block_type|element_type to element_id|block_type.
    
    The frontend sends keys in format: "element_id|block_type|element_type"
    Since element_id + block_type should be unique within a section, we simplify to: "element_id|block_type"
    
    Args:
        section_element_overrides_frontend: Dictionary with keys in format "element_id|block_type|element_type"
    
    Returns:
        Dictionary with simplified keys "element_id|block_type" mapping to element data
    
    Raises:
        ValueError: If the same element_id|block_type combination appears with different element_types
    """
    simplified_mapping = {}
    
    for full_key, element_data in section_element_overrides_frontend.items():
        # Parse the key: element_id|block_type|element_type
        parts = full_key.split('|')
        if len(parts) == 3:
            element_id_part, block_type_part, element_type_part = parts
            simplified_key = f"{element_id_part}|{block_type_part}"
            
            # Assert uniqueness - same element_id|block_type should not appear with different element_types
            if simplified_key in simplified_mapping:
                raise ValueError(
                    f"Duplicate element_id|block_type combination found: {simplified_key}. "
                    f"This should be unique within a section. "
                    f"Found with element_types: {simplified_mapping[simplified_key]['_element_type']} and {element_type_part}"
                )
            
            # Store with metadata about original element_type for debugging
            simplified_mapping[simplified_key] = {**element_data, '_element_type': element_type_part}
    
    return simplified_mapping


# ============================================================================
# Container Color (No Override Needed - Already Deterministic)
# ============================================================================

def autopopulate_section_backgrounds_element_override(
    inp: BackgroundColorAutopopInputModel,
    element_styles_mapping: Optional[Dict[str, Any]] = None,
    providers: Dict[str, Any] = {}
) -> BackgroundColorAutopopOutputModel:
    """
    Element override version of container color generator.
    Randomly samples background colors from the brand palette for each container.
    TODO: Later, use element_styles_mapping for deterministic colors.
    """
    # Extract all background colors from palette (for fallback)
    background_colors = extract_background_colors_from_palette(inp.brand_palette)
    available_colors = list(background_colors.values())  # List of hex values
    
    # Build output mappings - one per section_information entry
    mappings = []
    
    for entry in inp.section_information:
        # Determine color to use
        final_color = None
        
        # Try to get color from frontend if element_styles_mapping is provided
        brand_palette_provider = None
        if element_styles_mapping:
            # Get section-level overrides from frontend
            brand_palette_provider = get_brand_palette_provider_for_section(providers)
            section_element_overrides_frontend = get_section_overrides_from_frontend(
                entry.section_id, element_styles_mapping
            )
            
            # Build simplified mapping without element_type (element_id|block_type should be unique)
            simplified_mapping = create_simplified_element_mapping(section_element_overrides_frontend)
            
            # Lookup using simplified key
            block_type = entry.block_type or "wwai_base_settings"
            lookup_key = f"{entry.element_id}|{block_type}"
            
            if lookup_key in simplified_mapping:
                element_override = simplified_mapping[lookup_key]
                
                # Check if it has color property
                if 'color' in element_override:
                    color_info = element_override['color']
                    selected_key = color_info['selected_key']
                    background_color_hex = brand_palette_provider.get_hex_from_background_color_enum(selected_key)
                    if background_color_hex:
                        final_color = background_color_hex
                        # logger.info(f"      🎨 Using FRONTEND color for {entry.element_id}: {final_color}")
                    else:
                        final_color = random.choice(available_colors)
                        # logger.info(f"      🎲 Using RANDOM color for {entry.element_id}: {final_color}")
        
        # Fallback to random color if not found in frontend
        if final_color is None:
            final_color = random.choice(available_colors)
            # logger.info(f"      🎲 Using RANDOM color for {entry.element_id}: {final_color}")
        
        mappings.append(
            BackgroundColorAutopopSectionBackgroundColor(
                section_id=entry.section_id,
                element_id=entry.element_id,
                block_type=(entry.block_type or "wwai_base_settings"),
                background_color_hex=final_color,
            )
        )
    
    return BackgroundColorAutopopOutputModel(mappings=mappings)


# ============================================================================
# Text Color with Element Override
# ============================================================================

def autopopulate_text_variants_for_backgrounds_element_override(
    inp: BackgroundConditionedTextColorAutopopSectionInputModel,
    mode: str = "random_element",
    element_styles_mapping: Optional[Dict[str, Any]] = None
) -> BackgroundConditionedTextColorOutputModel:
    """
    Element override version of text color generator.
    For now, calls the original function with mode.
    TODO: Later, use element_styles_mapping instead of random when mode="frontend_driven".
    """
    swatches = extract_text_swatches_strict(inp.possible_text_colors)
    # Handle random_element mode
    section_elements_override = {}
    if mode == "random_element" and hasattr(inp, 'section_elements') and inp.section_elements:
        available_roles = list(swatches.keys())
        
        for section_id, elements in inp.section_elements.items():
            # Get frontend overrides for this section if available
            simplified_mapping = {}
            if element_styles_mapping:
                section_element_overrides_frontend = get_section_overrides_from_frontend(
                    section_id, element_styles_mapping
                )
                simplified_mapping = create_simplified_element_mapping(section_element_overrides_frontend)

            overrides = []
            for element in elements:
                # Try to get text color from frontend
                text_color_type = get_frontend_value_for_element(
                    element, simplified_mapping, 'color', available_roles, element.element_id
                )
                
                # Fallback to random if not found in frontend
                if text_color_type is None:
                    text_color_type = random.choice(available_roles)
                    # logger.info(f"      🎲 Using RANDOM text color for {element.element_id}: {text_color_type.value}")
                else:
                    pass
                    # logger.info(f"      🎨 Using FRONTEND text color for {element.element_id}: {text_color_type.value}")
                
                # Create ModuleElementWithOutput instance
                overrides.append(
                    ModuleElementWithOutput(
                        element=element if isinstance(element, ModuleElement) else ModuleElement(**element),
                        output={"text_color_type": text_color_type.value}
                    )
                )
            
            section_elements_override[section_id] = overrides
    
    return BackgroundConditionedTextColorOutputModel(
        texts=[],
        section_elements_override=section_elements_override
    )


# ============================================================================
# Button Color with Element Override
# ============================================================================

def autopopulate_button_variants_for_backgrounds_element_override(
    inp: BackgroundConditionedButtonColorAutopopSectionInputModel,
    mode: str = "random_element",
    element_styles_mapping: Optional[Dict[str, Any]] = None
) -> BackgroundConditionedButtonColorOutputModel:
    """
    Element override version of button color generator.
    For now, calls the original function with mode.
    TODO: Later, use element_styles_mapping instead of random when mode="frontend_driven".
    """
    swatches = extract_button_swatches_strict(inp.possible_button_colors)

    section_elements_override = {}
    if mode == "random_element" and hasattr(inp, 'section_elements') and inp.section_elements:
        available_variants = list(swatches.keys())
        
        for section_id, elements in inp.section_elements.items():
            # Get frontend overrides for this section if available
            simplified_mapping = {}
            if element_styles_mapping:
                section_element_overrides_frontend = get_section_overrides_from_frontend(
                    section_id, element_styles_mapping
                )
                simplified_mapping = create_simplified_element_mapping(section_element_overrides_frontend)

            overrides = []
            for element in elements:
                # Try to get button color from frontend (buttons use 'semantic_name' property)
                button_color_type = get_frontend_value_for_element(
                    element, simplified_mapping, 'semantic_name', available_variants, element.element_id
                )
                
                # Fallback to random if not found in frontend
                if button_color_type is None:
                    button_color_type = random.choice(available_variants)
                    # logger.info(f"      🎲 Using RANDOM button color for {element.element_id}: {button_color_type.value}")
                else:
                    pass
                    # logger.info(f"      🎨 Using FRONTEND button color for {element.element_id}: {button_color_type.value}")
                
                # Create ModuleElementWithOutput instance
                overrides.append(
                    ModuleElementWithOutput(
                        element=element if isinstance(element, ModuleElement) else ModuleElement(**element),
                        output={"button_color_type": button_color_type.value}
                    )
                )
            
            section_elements_override[section_id] = overrides
    
    return BackgroundConditionedButtonColorOutputModel(
        buttons=[],
        section_elements_override=section_elements_override
    )


# ============================================================================
# Misc Color with Element Override
# ============================================================================

def autopopulate_misc_variants_for_backgrounds_element_override(
    inp: BackgroundConditionedMiscElementAutopopSectionInputModel,
    mode: str = "random_element",
    element_styles_mapping: Optional[Dict[str, Any]] = None
) -> BackgroundConditionedMiscElementOutputModel:
    """
    Element override version of misc color generator.
    For now, calls the original function with mode.
    TODO: Later, use element_styles_mapping instead of random when mode="frontend_driven".
    """
    swatches = extract_misc_swatches_strict(inp.misc_color_sheet)
    # Handle random_element mode
    section_elements_override = {}
    if mode == "random_element" and hasattr(inp, 'section_elements') and inp.section_elements:
        available_roles = list(swatches.keys())
        
        for section_id, elements in inp.section_elements.items():
            # Get frontend overrides for this section if available
            simplified_mapping = {}
            if element_styles_mapping:
                section_element_overrides_frontend = get_section_overrides_from_frontend(
                    section_id, element_styles_mapping
                )
                simplified_mapping = create_simplified_element_mapping(section_element_overrides_frontend)

            overrides = []
            for element in elements:
                # Extract element_type
                element_type = element.element_type if hasattr(element, 'element_type') else element.get('element_type')
                
                # Try to get misc color from frontend
                misc_color_from_frontend = get_frontend_value_for_element(
                    element, simplified_mapping, 'color', available_roles, element.element_id
                )
                
                if misc_color_from_frontend:
                    pass
                    # logger.info(f"      🎨 Using FRONTEND misc color for {element.element_id} ({element_type}): {misc_color_from_frontend.value}")
                
                # Build output based on element_type - only include relevant colors
                output = build_misc_color_output_by_element_type(
                    element_type, 
                    element.element_id, 
                    misc_color_from_frontend, 
                    available_roles
                )
                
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
        misc_elements=[],
        section_elements_override=section_elements_override
    )


# ============================================================================
# Semantic Name with Element Override
# ============================================================================

def infer_semantic_names_element_override(
    inp: SectionElementSemanticNameInferenceInputModel,
    element_styles_mapping: Optional[Dict[str, Any]] = None
) -> SectionElementSemanticNameInferenceOutputModel:
    """
    Element override version of semantic name inference.
    Randomly samples semantic names from available TextRole options.
    TODO: Later, use element_styles_mapping for deterministic semantic names.
    """
    # Available semantic names for non-product text elements
    available_roles = NON_PRODUCT_ROLE_ORDER  # [MAIN_HEADING, SECTION_HEADING, SUBHEADING, BODY_TEXT, AUX_TEXT]
    
    # Build output mappings
    mappings = []
    
    # Group by section_id for frontend lookup
    section_grouped = {}
    for element_info in inp.section_info:
        if element_info.section_id not in section_grouped:
            section_grouped[element_info.section_id] = []
        section_grouped[element_info.section_id].append(element_info)
    
    for section_id, element_infos in section_grouped.items():
        # Get frontend overrides for this section if available
        simplified_mapping = {}
        if element_styles_mapping:
            section_element_overrides_frontend = get_section_overrides_from_frontend(
                section_id, element_styles_mapping
            )
            simplified_mapping = create_simplified_element_mapping(section_element_overrides_frontend)
        
        for element_info in element_infos:
            # Try to get semantic name from frontend
            semantic_name_from_frontend = get_frontend_value_for_element(
                element_info, simplified_mapping, 'semantic_name', list(TextRole), element_info.element_id
            )
            
            # Fallback to random if not found in frontend
            if semantic_name_from_frontend is None:
                semantic_name_from_frontend = random.choice(available_roles)
                # logger.info(f"      🎲 Using RANDOM semantic name for {element_info.element_id}: {semantic_name_from_frontend.value}")
            else:
                pass
                # logger.info(f"      🎨 Using FRONTEND semantic name for {element_info.element_id}: {semantic_name_from_frontend.value}")
            
            mappings.append(
                SectionElementSemanticNameInferenceMapping(
                    section_id=element_info.section_id,
                    element_id=element_info.element_id,
                    block_type=element_info.block_type,
                    semantic_name=semantic_name_from_frontend,
                )
            )
    
    return SectionElementSemanticNameInferenceOutputModel(mappings=mappings)

