"""
Utilities for handling element-level overrides.
Supports both parent-level (container) and element-level color assignments.
"""
from typing import Dict, Any, Optional
import logging
logger = logging.getLogger(__name__)

def extract_element_overrides(module_name: str, agents_output: Dict[str, Any]) -> Dict[tuple, Dict[str, Any]]:
    """
    Extract element-level overrides from section_elements_override.
    
    Args:
        module_name: The name of the module
        agents_output: Output from agents run in parallel
        
    Returns:
        Dictionary mapping (section_id, element_id, block_type, block_index) -> output dict
    """
    element_overrides = {}
    
    if module_name not in agents_output:
        return element_overrides
    
    agent_output = agents_output[module_name]
    
    # Check if section_elements_override exists
    if 'section_elements_override' not in agent_output or not agent_output['section_elements_override']:
        return element_overrides
    
    # Extract element-level overrides
    for section_id, elements_with_output in agent_output['section_elements_override'].items():
        for elem_with_output in elements_with_output:
            element = elem_with_output['element']
            output = elem_with_output['output']
            
            # Create lookup key: (section_id, element_id, block_type, block_index)
            key = (
                section_id,
                element['element_id'],
                element['block_type'],
                element['block_index']
            )
            element_overrides[key] = output
    
    logger.info(f"   📊 Extracted {len(element_overrides)} element-level overrides for {module_name}")
    return element_overrides


# ============================================================================
# Button Color Getters
# ============================================================================

def get_element_level_button_color(section_id, element_context, element_overrides):
    """
    Get element-specific button color override(s).
    
    Returns:
        - If non-repeating: Single value (str) or None
        - If repeating blocks: Dict[block_index, color_value] or None
    """
    element_id = element_context.element_id
    block_type = element_context.block_type if element_context.block_type else 'wwai_base_settings'
    
    # Non-repeating element
    if element_context.block_type is None:
        element_key = (section_id, element_id, block_type, -1)
        if element_key in element_overrides:
            return element_overrides[element_key].get('button_color_type')
        return None
    
    # Repeating block - check each block index
    block_size = element_context.element_agent_context.block_size
    block_colors = {}
    
    # There might be a case, where although this is a block, the block size might be -1
    # This happens because while element might be defined inside a block, the property corresponding to 
    # the module might be defined at section level. For example border color of a tag container    
    if block_size > 0:
        for index in range(block_size):
            element_key = (section_id, element_id, block_type, index)
            if element_key in element_overrides:
                color = element_overrides[element_key].get('button_color_type')
                if color is not None:
                    block_colors[index] = color
        
        # Assert: If ANY block has override, ALL must have it
        if block_colors:
            assert len(block_colors) == block_size, (
                f"Partial overrides not allowed for {element_id}! "
                f"Expected {block_size} blocks, got overrides for {len(block_colors)} blocks (indices: {list(block_colors.keys())})"
            )
            return block_colors  # Return dict {0: color, 1: color, ...}
    
    else:
        element_key = (section_id, element_id, block_type, -1)
        if element_key in element_overrides:
            return element_overrides[element_key].get('button_color_type')
        
        # this is useful for semantic name inference. In case of element overrides,
        # the block size for semantic name will be -1, so that block size is passed here
        # because the properties are defined outside block, however color is defined inside block.
        # thus we pick 0, ideally we can look for more block index and return the count.
        element_key = (section_id, element_id, block_type, 0)
        if element_key in element_overrides:
            return element_overrides[element_key].get('button_color_type')

    return None


def get_parent_level_button_color(section_index, element_context, module_grouped_response):
    """Get parent container's button color."""
    parent_element_id = element_context.element_agent_context.parent_element_id
    parent_element_block_type = element_context.element_agent_context.parent_element_block_type
    
    lookup_key = (section_index, parent_element_id, parent_element_block_type)
    # assert lookup_key in module_grouped_response, f"Lookup key {lookup_key} not found in module_grouped_response"
    
    return module_grouped_response.get(lookup_key, None)


# ============================================================================
# Text Color Getters
# ============================================================================

def get_element_level_text_color(section_id, element_context, element_overrides):
    """
    Get element-specific text color override(s).
    
    Returns:
        - If non-repeating: Single value (str) or None
        - If repeating blocks: Dict[block_index, color_value] or None
    """
    element_id = element_context.element_id
    block_type = element_context.block_type if element_context.block_type else 'wwai_base_settings'
    
    # Non-repeating element
    if element_context.block_type is None:
        element_key = (section_id, element_id, block_type, -1)
        if element_key in element_overrides:
            return element_overrides[element_key].get('text_color_type')
        return None
    
    # Repeating block - check each block index
    block_size = element_context.element_agent_context.block_size
    block_colors = {}
    
    for index in range(block_size):
        element_key = (section_id, element_id, block_type, index)
        if element_key in element_overrides:
            color = element_overrides[element_key].get('text_color_type')
            if color is not None:
                block_colors[index] = color
    
    # Assert: If ANY block has override, ALL must have it
    if block_colors:
        assert len(block_colors) == block_size, (
            f"Partial overrides not allowed for {element_id}! "
            f"Expected {block_size} blocks, got overrides for {len(block_colors)} blocks (indices: {list(block_colors.keys())})"
        )
        return block_colors  # Return dict {0: color, 1: color, ...}
    
    return None


def get_parent_level_text_color(section_index, element_context, module_grouped_response):
    """Get parent container's text color."""
    parent_element_id = element_context.element_agent_context.parent_element_id
    parent_element_block_type = element_context.element_agent_context.parent_element_block_type
    
    lookup_key = (section_index, parent_element_id, parent_element_block_type)
    # assert lookup_key in module_grouped_response, f"Lookup key {lookup_key} not found in module_grouped_response"
    
    return module_grouped_response.get(lookup_key, None)


# ============================================================================
# Misc Color Getters
# ============================================================================

def get_element_level_misc_colors(section_id, element_context, element_overrides):
    """
    Get element-specific misc color override(s).
    
    Returns:
        - If non-repeating: Dict with {'star': val, 'icon': val, 'border': val} or None
        - If repeating blocks: Dict[block_index, Dict[star/icon/border, val]] or None
    """
    element_id = element_context.element_id
    block_type = element_context.block_type if element_context.block_type else 'wwai_base_settings'
    
    # Non-repeating element
    if element_context.block_type is None:
        element_key = (section_id, element_id, block_type, -1)
        if element_key in element_overrides:
            override_output = element_overrides[element_key]
            return {
                'star': override_output.get('star_color_type'),
                'icon': override_output.get('icon_color_type'),
                'border': override_output.get('media_border_color_type')
            }
        return None
    
    # Repeating block - check each block index
    block_size = element_context.element_agent_context.block_size
    block_colors = {}

    # There might be a case, where although this is a block, the block size might be -1
    # This happens because while element might be defined inside a block, the property corresponding to 
    # the module might be defined at section level. For example border color of a tag container    
    if block_size > 0:
        for index in range(block_size):
            element_key = (section_id, element_id, block_type, index)
            if element_key in element_overrides:
                override_output = element_overrides[element_key]
                colors = {
                    'star': override_output.get('star_color_type'),
                    'icon': override_output.get('icon_color_type'),
                    'border': override_output.get('media_border_color_type')
                }
                # Only add if at least one color is set
                if any(colors.values()):
                    block_colors[index] = colors
        
        # Assert: If ANY block has override, ALL must have it
        if block_colors:
            assert len(block_colors) == block_size, (
                f"Partial overrides not allowed for {element_id}! "
                f"Expected {block_size} blocks, got overrides for {len(block_colors)} blocks (indices: {list(block_colors.keys())})"
            )
            return block_colors  # Return dict {0: {star:.., icon:..}, 1: {...}, ...}
    else:
        element_key = (section_id, element_id, block_type, -1)
        if element_key in element_overrides:
            override_output = element_overrides[element_key]
            return {
                'star': override_output.get('star_color_type'),
                'icon': override_output.get('icon_color_type'),
                'border': override_output.get('media_border_color_type')
            }
    
    return None


def get_parent_level_misc_colors(section_index, element_context, module_grouped_response):
    """Get parent container's misc colors."""
    parent_element_id = element_context.element_agent_context.parent_element_id
    parent_element_block_type = element_context.element_agent_context.parent_element_block_type
    
    lookup_key = (section_index, parent_element_id, parent_element_block_type)
    # assert lookup_key in module_grouped_response, f"Lookup key {lookup_key} not found in module_grouped_response"
    
    misc_colors = module_grouped_response.get(lookup_key, None)
    if misc_colors is None:
        return None
    
    return {
        'star': misc_colors['star'],
        'icon': misc_colors['icon'],
        'border': misc_colors['border']
    }

