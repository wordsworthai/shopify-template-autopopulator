"""
Agent-based template-level populator that copies through settings.
If agent output is present, we use that, instead of just copying.
"""
from typing import Dict, Any, List
from template_json_builder.models.autopop_dataclasses.pipeline_dataclasses import TemplateModuleLevelContext, ElementModuleLevelOutput
from template_json_builder.autopopulation.autopopulators.copy_utils import deep_copy_settings
from template_json_builder.autopopulation.autopopulators.template_level_populators import template_level_populator
from template_json_builder.autopopulation import agent_output_utils
from template_json_builder.models.autopop_dataclasses.prompt_spec import brand_palette
from template_json_builder.models.schema_and_code.element_level_properties import AutopopulationModuleTypes, ElementType
from template_json_builder.autopopulation.autopopulators.utils import agent_value_setter_utils, element_override_utils
from template_json_builder.autopopulation.autopopulators.utils.brand_palette_utils import get_brand_palette_provider_for_section
import logging
logger = logging.getLogger(__name__)

# ============================================================================
# Common Helper Functions
# ============================================================================

def resolve_color_type_to_hex(
    color_type_or_dict,
    color_mapping,
    enum_class,
    aliases=None
):
    """
    Resolve color type(s) to hex value(s).
    
    Args:
        color_type_or_dict: Can be:
            - Single value (str or enum)
            - Dict[int, str/enum] for per-block values
        color_mapping: Dict mapping color names to hex values
        enum_class: Enum class (ButtonVariant, FontColorRole, etc.)
        aliases: Optional dict for fallback mappings
    
    Returns:
        - Single hex str if input is single value
        - Dict[int, hex_str] if input is dict
    """
    if isinstance(color_type_or_dict, dict):
        # Per-block resolution
        block_hex_values = {}
        for block_idx, color_type in color_type_or_dict.items():
            _, hex_value = agent_output_utils.resolve_map_by_enum_or_value(
                color_type,
                color_mapping,
                enum_class,
                aliases=aliases
            )
            block_hex_values[block_idx] = hex_value
        return block_hex_values
    else:
        # Single value resolution
        _, hex_value = agent_output_utils.resolve_map_by_enum_or_value(
            color_type_or_dict,
            color_mapping,
            enum_class,
            aliases=aliases
        )
        return hex_value


def choose_element_or_parent_value(element_value, parent_value):
    """
    Choose element-level value if it exists, otherwise use parent-level.
    
    Returns:
        Chosen value (can be str, enum, dict, or None becomes parent)
    """
    # Uncomment this assertion if we need to verify element level properties are being 
    # passed properly.
    # assert element_value is not None
    return element_value if element_value is not None else parent_value


def get_misc_color_key_for_element_type(element_type):
    """
    Determine which color key to use based on element type.
    
    Returns:
        'star', 'icon', or 'border'
    """
    if element_type == ElementType.STAR.value:
        return 'star'
    elif element_type == ElementType.ICON.value:
        return 'icon'
    else:  # container, tag_container, video, image
        return 'border'


def extract_color_from_misc_colors(misc_colors_or_dict, color_key):
    """
    Extract the specific color we need from misc colors structure.
    
    Args:
        misc_colors_or_dict: Can be:
            - Dict with {'star': val, 'icon': val, 'border': val}
            - Dict[int, Dict['star'/'icon'/'border', val]] for repeating blocks
            - None
        color_key: Which color to extract ('star', 'icon', or 'border')
    
    Returns:
        - Single color value (str) for non-repeating
        - Dict[int, color_value] for repeating blocks
        - None if no colors
    """
    if misc_colors_or_dict is None:
        return None
    
    # Check if this is a repeating block dict {0: {star:..}, 1: {star:..}}
    if isinstance(misc_colors_or_dict, dict) and not any(k in ['star', 'icon', 'border'] for k in misc_colors_or_dict.keys()):
        # Per-block dict
        return {idx: colors[color_key] for idx, colors in misc_colors_or_dict.items()}
    else:
        # Single value dict
        return misc_colors_or_dict.get(color_key)


def apply_misc_color_to_settings(
    copied_settings,
    hex_value,
    element_type
):
    """
    Apply misc color hex value to settings using appropriate setter.
    
    Args:
        copied_settings: Deep copied module settings
        hex_value: Hex color value (str or Dict[int, str])
        element_type: Element type to determine which setter to use
    
    Returns:
        Updated settings
    """
    if element_type == ElementType.ICON.value or element_type == ElementType.STAR.value:
        return agent_value_setter_utils.set_icon_or_star_colors_for_section_or_blocks(
            copied_settings,
            hex_value
        )
    elif element_type == element_type == ElementType.INPUT.value:
        # Input has two fields: border color and border color on focus. We assign same color for both.
        return agent_value_setter_utils.set_element_background_hex_for_section_or_blocks_multiple_fields(
            copied_settings,
            hex_value,
            num_allowed_fields=2
        )
    else:
        return agent_value_setter_utils.set_element_background_hex_for_section_or_blocks(
            copied_settings,
            hex_value
        )


# ============================================================================
# Apply Functions (Handle Both Element and Parent Level)
# ============================================================================

def apply_container_background_color(
    section_id, 
    element_context, 
    module_grouped_response
):
    element_id = element_context.element_id
    block_type = element_context.block_type if element_context.block_type is not None else 'wwai_base_settings'
    key = (section_id, element_id, block_type)
    assert key in module_grouped_response, f"Key {key} not found in module_grouped_response"
    background_color_hex = module_grouped_response[key]
    # Deep copy, so we dont overrwite existing ones.
    copied_module_settings = deep_copy_settings(element_context.module_settings)
    generated_module_settings = agent_value_setter_utils.set_background_hex_for_section_or_blocks(
        copied_module_settings, 
        background_color_hex
    )
    return generated_module_settings


def apply_button_color(
    section_id, 
    section_index, 
    element_context, 
    module_grouped_response,
    element_overrides,
    brand_style_pack_provider
):
    # Get both element-level and parent-level values
    element_level_value = element_override_utils.get_element_level_button_color(
        section_id, element_context, element_overrides
    )
    parent_level_value = element_override_utils.get_parent_level_button_color(
        section_index, element_context, module_grouped_response
    )
    
    # Choose element or parent value
    color_value = choose_element_or_parent_value(element_level_value, parent_level_value)
    
    # Resolve color type(s) to hex value(s)
    hex_value = resolve_color_type_to_hex(
        color_value,
        brand_style_pack_provider.get_all_button_colors(),
        brand_palette.ButtonVariant
    )
    
    # Apply to settings
    copied_module_settings = deep_copy_settings(element_context.module_settings)
    return agent_value_setter_utils.set_element_background_hex_for_section_or_blocks(
        copied_module_settings,
        hex_value
    )


def apply_text_color(
    section_id,
    section_index,
    element_context,
    module_grouped_response,
    element_overrides,
    brand_style_pack_provider
):
    # Get both element-level and parent-level values
    element_level_value = element_override_utils.get_element_level_text_color(
        section_id, element_context, element_overrides
    )
    parent_level_value = element_override_utils.get_parent_level_text_color(
        section_index, element_context, module_grouped_response
    )

    # Choose element or parent value
    color_value = choose_element_or_parent_value(element_level_value, parent_level_value)

    # Resolve color type(s) to hex value(s)
    hex_value = resolve_color_type_to_hex(
        color_value,
        dict(brand_style_pack_provider.list_text_font_colors(return_label=True)),
        brand_palette.FontColorRole
    )

    copied_module_settings = deep_copy_settings(element_context.module_settings)
    try:
        result = agent_value_setter_utils.set_element_background_hex_for_section_or_blocks(
            copied_module_settings,
            hex_value
        )
        return result
    except (ValueError, TypeError) as e:
        logger.error(f"Failed to apply agent output for element_id={element_context.element_id}: {e}")
        raise AssertionError(f"Failed to apply agent output for element_id={element_context.element_id}: {e}") from e


def apply_link_color(
    section_id,
    section_index,
    element_context,
    module_grouped_response,
    element_overrides,
    brand_style_pack_provider
):
    """Apply link color (same FontColorRole logic as text)."""
    parent_level_value = element_override_utils.get_parent_level_text_color(
        section_index, element_context, module_grouped_response
    )
    color_value = choose_element_or_parent_value(None, parent_level_value)

    hex_value = resolve_color_type_to_hex(
        color_value,
        dict(brand_style_pack_provider.list_text_font_colors(return_label=True)),
        brand_palette.FontColorRole
    )

    copied_module_settings = deep_copy_settings(element_context.module_settings)
    # Link can have 1 key (section-level) or 3 keys per block (color, underline_color, color_hover)
    num_fields = 1
    if copied_module_settings.section_settings:
        num_fields = len(copied_module_settings.section_settings)
    elif copied_module_settings.template_block_settings:
        first_block = copied_module_settings.template_block_settings[0]
        num_fields = len(first_block.values) if first_block.values else 1
    try:
        if num_fields > 1:
            result = agent_value_setter_utils.set_element_background_hex_for_section_or_blocks_multiple_fields(
                copied_module_settings,
                hex_value,
                num_allowed_fields=num_fields
            )
        else:
            result = agent_value_setter_utils.set_element_background_hex_for_section_or_blocks(
                copied_module_settings,
                hex_value
            )
        return result
    except (ValueError, TypeError) as e:
        logger.error(f"Failed to apply agent output for element_id={element_context.element_id}: {e}")
        raise AssertionError(f"Failed to apply agent output for element_id={element_context.element_id}: {e}") from e


def apply_input_color(
    section_id,
    section_index,
    element_context,
    module_grouped_response,
    element_overrides,
    brand_style_pack_provider
):
    """Apply input color (FontColorRole logic for input, checkbox, dropdown)."""
    parent_level_value = element_override_utils.get_parent_level_text_color(
        section_index, element_context, module_grouped_response
    )
    color_value = choose_element_or_parent_value(None, parent_level_value)

    hex_value = resolve_color_type_to_hex(
        color_value,
        dict(brand_style_pack_provider.list_text_font_colors(return_label=True)),
        brand_palette.FontColorRole
    )

    copied_module_settings = deep_copy_settings(element_context.module_settings)
    try:
        result = agent_value_setter_utils.set_element_background_hex_for_section_or_blocks(
            copied_module_settings,
            hex_value
        )
        return result
    except (ValueError, TypeError) as e:
        logger.error(f"Failed to apply agent output for element_id={element_context.element_id}: {e}")
        raise AssertionError(f"Failed to apply agent output for element_id={element_context.element_id}: {e}") from e



def apply_misc_color(
    section_id, 
    section_index, 
    element_context,
    module_grouped_response,
    element_overrides,
    brand_style_pack_provider
):
    """
    Apply misc color (star, icon, or border) to element.
    Handles element-level overrides with fallback to parent container colors.
    """
    element_type = element_context.element_type

    assert element_type in [
        ElementType.STAR.value, 
        ElementType.ICON.value, 
        ElementType.CONTAINER.value, 
        ElementType.TAG_CONTAINER.value, 
        ElementType.VIDEO.value, 
        ElementType.IMAGE.value,
        ElementType.INPUT.value,
        ElementType.CHECKBOX.value,
        ElementType.DROPDOWN.value,
    ], "Found unsupported element: " + element_type

    # Step 1: Determine which color key we need (star, icon, or border)
    color_key = get_misc_color_key_for_element_type(element_type)
    
    # Step 2: Get element and parent color structures
    element_level_colors = element_override_utils.get_element_level_misc_colors(
        section_id, element_context, element_overrides
    )
    parent_level_colors = element_override_utils.get_parent_level_misc_colors(
        section_index, element_context, module_grouped_response
    )
    
    # Step 3: Extract the specific color for this element type
    element_level_value = extract_color_from_misc_colors(element_level_colors, color_key)
    parent_level_value = parent_level_colors.get(color_key, None) if parent_level_colors else None
    
    # Step 4: Choose element or parent value
    color_value = choose_element_or_parent_value(element_level_value, parent_level_value)
    
    # Step 5: Resolve color type(s) to hex value(s)
    aliases = {"special_element_color_2": "special_element_color_1"}
    hex_value = resolve_color_type_to_hex(
        color_value,
        dict(brand_style_pack_provider.list_aux_colors(return_label=True)),
        brand_palette.AuxColorRole,
        aliases=aliases
    )
    
    # Step 6: Apply to settings using appropriate setter
    copied_module_settings = deep_copy_settings(element_context.module_settings)
    return apply_misc_color_to_settings(
        copied_module_settings,
        hex_value,
        element_type
    )


def group_module_agent_output(module_name: str, agents_output: Dict[str, Any]) -> Dict[str, Any]:
    """
    Group agent output by module type (parent container level).
    
    Args:
        module_name: The name of the module
        agents_output: Output from agents run in parallel
        
    Returns:
        Grouped response for the module (parent-level)
    """
    if module_name == AutopopulationModuleTypes.CONTAINER_COLOR.value:
        container_color_agent_output = agents_output[AutopopulationModuleTypes.CONTAINER_COLOR.value]
        return agent_output_utils.group_background_container_color(container_color_agent_output)
    elif module_name == AutopopulationModuleTypes.ELEMENT_BUTTON_COLOR.value:
        button_color_agent_output = agents_output[AutopopulationModuleTypes.ELEMENT_BUTTON_COLOR.value]
        return agent_output_utils.group_button_color_types(button_color_agent_output)
    elif module_name == AutopopulationModuleTypes.ELEMENT_TEXT_COLOR.value:
        text_color_agent_output = agents_output[AutopopulationModuleTypes.ELEMENT_TEXT_COLOR.value]
        return agent_output_utils.group_text_color_types(text_color_agent_output)
    elif module_name == AutopopulationModuleTypes.ELEMENT_MISC_COLOR.value:
        misc_color_agent_output = agents_output[AutopopulationModuleTypes.ELEMENT_MISC_COLOR.value]
        return agent_output_utils.group_misc_color_types(misc_color_agent_output)
    elif module_name == AutopopulationModuleTypes.ELEMENT_INPUT_COLOR.value:
        input_color_agent_output = agents_output.get(AutopopulationModuleTypes.ELEMENT_INPUT_COLOR.value)
        if input_color_agent_output is not None:
            return agent_output_utils.group_input_color_types(input_color_agent_output)
        return None
    else:
        raise ValueError(f"Module name {module_name} is not allowed in template level populator.")


def generate_element_level_module_settings(
    section_id, 
    section_index,
    element_context, 
    module_name, 
    module_grouped_response,
    element_overrides,
    brand_style_pack_provider
):
    """
    Generate element level module settings.
    """
    if module_name == AutopopulationModuleTypes.CONTAINER_COLOR.value:
        return apply_container_background_color(
            section_id, 
            element_context, 
            module_grouped_response
        )
    elif module_name == AutopopulationModuleTypes.ELEMENT_BUTTON_COLOR.value:
        return apply_button_color(
            section_id, 
            section_index, 
            element_context, 
            module_grouped_response, 
            element_overrides, 
            brand_style_pack_provider
        )
    elif module_name == AutopopulationModuleTypes.ELEMENT_TEXT_COLOR.value:
        if element_context.element_type == ElementType.LINK.value:
            return apply_link_color(
                section_id,
                section_index,
                element_context,
                module_grouped_response,
                element_overrides,
                brand_style_pack_provider
            )
        else:
            return apply_text_color(
                section_id,
                section_index,
                element_context,
                module_grouped_response,
                element_overrides,
                brand_style_pack_provider
            )
    elif module_name == AutopopulationModuleTypes.ELEMENT_MISC_COLOR.value:
        return apply_misc_color(
            section_id, 
            section_index, 
            element_context, 
            module_grouped_response, 
            element_overrides, 
            brand_style_pack_provider
        )
    elif module_name == AutopopulationModuleTypes.ELEMENT_INPUT_COLOR.value:
        return apply_input_color(
            section_id,
            section_index,
            element_context,
            module_grouped_response,
            element_overrides,
            brand_style_pack_provider
        )
    else:
        raise ValueError(f"Module name {module_name} is not allowed in template level populator.")



class AgentOrCopyTemplatePopulator(template_level_populator.TemplateLevelPopulator):
    """
    template-level populator that copies through settings. If agent output is present, we use that, instead of just copying.
    """
    
    def __init__(self, module_name: str):
        super().__init__(module_name)
    
    def populate_template_module_settings(
        self, 
        template_context: TemplateModuleLevelContext,
        providers: Dict[str, Any],
        agents_output: Dict[str, Any]
    ) -> Dict[str, List[ElementModuleLevelOutput]]:
        """
        Agentic version of the template-level populator that copies through settings.
        If agent output is present, we use that, instead of just copying.
        
        Args:
            template_context: The template context containing section module contexts
            providers: Metadata providers
            agents_output: Agents output
        Returns:
            SectionAgentsOutput with copied settings
        """
        if self.module_name not in agents_output:
            logger.info(f"Running Copy Populator for: {self.module_name}")
            no_op_results = template_level_populator.DefaultCopyTemplatePopulator(self.module_name).populate_template_module_settings(
                template_context,
                providers,
                agents_output
            )
            return no_op_results

        # Group agent output by module type (parent-level)
        module_grouped_response = group_module_agent_output(self.module_name, agents_output)

        # Extract element-level overrides
        element_overrides = element_override_utils.extract_element_overrides(
            self.module_name, 
            agents_output
        )

        # Create a dictionary to store section element outputs for this module.
        section_keyed_outputs = {}
        # Process the module using the populator.
        for section_context in template_context.sections:
            section_id = section_context.section_id
            section_index = section_context.section_agent_context.section_index
            # logger.info(f"      🔍 Processing section: {section_id} with name: {section_context.section_name}")
            
            # Collect element outputs for this section
            section_element_outputs = []
            for element_context in section_context.element_module_level_context:
                # Get the appropriate brand palette provider for this section
                brand_palette_provider = get_brand_palette_provider_for_section(providers)

                # Populate module settings for this element.
                generated_module_settings  = generate_element_level_module_settings(
                    section_id,
                    section_index,
                    element_context,
                    self.module_name,
                    module_grouped_response,
                    element_overrides,
                    brand_palette_provider
                )

                # Create element output with the processed module settings
                element_output = ElementModuleLevelOutput(
                    element_id=element_context.element_id,
                    element_type=element_context.element_type,
                    block_type=element_context.block_type,
                    module_name=self.module_name,
                    module_settings=generated_module_settings
                )
                section_element_outputs.append(element_output)
            
            # Store section outputs
            if section_id not in section_keyed_outputs:
                section_keyed_outputs[section_id] = []
            section_keyed_outputs[section_id].extend(section_element_outputs)
        return section_keyed_outputs
