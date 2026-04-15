"""
Settings extraction utilities for getting existing values from template JSON.
"""

from typing import Dict, List, Any
from collections import defaultdict
from template_json_builder.models.autopop_dataclasses.section_autopopulation import SectionAndBlockSettings, TemplateBlockSettings, BlockAddress
import logging
logger = logging.getLogger(__name__)

def extract_element_settings(
    element_id: str,
    element_section_and_block_settings: Dict[str, Any],
    section_template_json: dict
) -> SectionAndBlockSettings:
    """
    Extract existing settings for a specific element from template JSON.
    
    Args:
        element_id: Element identifier
        expected_section_settings: List of fields that should be in section settings
        expected_block_settings: Dict mapping block types to lists of expected fields
        section_template_json: Template JSON with presets
        
    Returns:
        SectionAndBlockSettings for the element
    """
    section_settings = {}
    template_block_settings = []
    
    num_missing_section_settings = 0
    num_found_section_settings = 0
    # Extract section settings for this element
    for setting_id in element_section_and_block_settings['section']:
        value = section_template_json.get("settings", {}).get(setting_id)
        if value is None:
            num_missing_section_settings += 1
            section_settings[setting_id] = "_WWAI_MISSING_SECTION_SETTING_"
        else:
            num_found_section_settings += 1
            section_settings[setting_id] = value
    
    if num_missing_section_settings > 0:
        logger.warning(f"WARNING: {num_missing_section_settings} section settings are missing for {element_id}")
    
    # Extract block settings for this element
    block_type_index_counter = defaultdict(int)
    
    logger.info(f"Block order: {section_template_json.get('block_order', [])}")
    num_missing_block_settings = 0
    num_found_block_settings = 0
    for block_id in section_template_json.get("block_order", []):
        block = section_template_json.get("blocks", {}).get(block_id)
        assert block is not None, ("ERROR: Missing block: ", block_id)

        assert isinstance(block, dict), ("ERROR: Block is not a dict: ", block)

        block_type = block.get("type", None)
        assert block_type is not None, ("ERROR: Missing block type: ", block)

        block_index = block_type_index_counter[block_type]
        block_type_index_counter[block_type] += 1
        
        # Check if this block has settings for our element
        
        element_block_settings = {}
        if block_type in element_section_and_block_settings['blocks']:
            for setting_id in element_section_and_block_settings['blocks'][block_type]:
                value = block.get("settings", {}).get(setting_id)
                if value is None:
                    num_missing_block_settings += 1
                    element_block_settings[setting_id] = "_WWAI_MISSING_BLOCK_SETTING_"
                else:
                    num_found_block_settings += 1
                    element_block_settings[setting_id] = value
        
        if element_block_settings:
            address = BlockAddress(block_type=block_type, block_index=block_index, block_id=block_id)
            template_block_settings.append(
                TemplateBlockSettings(address=address, values=element_block_settings)
            )

    logger.info(f"Settings: Found / Missing: {num_found_section_settings} / {num_missing_section_settings}")
    logger.info(f"Block settings: Found / Missing: {num_found_block_settings} / {num_missing_block_settings}")

    return SectionAndBlockSettings(
        section_settings=section_settings,
        template_block_settings=template_block_settings
    )


def extract_element_settings_expanded(
    element_id: str,
    element_section_and_block_settings: Dict[str, Any],
    section_template_json: dict
) -> SectionAndBlockSettings:
    """
    Extract existing settings for a specific element from expanded format template JSON.
    
    Args:
        element_id: Element identifier
        element_section_and_block_settings: Dict with 'section' and 'blocks' keys
        section_template_json: Expanded format template JSON with blocks as list
        
    Returns:
        SectionAndBlockSettings for the element
    """
    section_settings = {}
    template_block_settings = []
    
    num_missing_section_settings = 0
    num_found_section_settings = 0
    
    # Extract section settings for this element (same as regular format)
    for setting_id in element_section_and_block_settings['section']:
        value = section_template_json.get("settings", {}).get(setting_id)
        if value is None:
            num_missing_section_settings += 1
            section_settings[setting_id] = "_WWAI_MISSING_SECTION_SETTING_"
        else:
            num_found_section_settings += 1
            section_settings[setting_id] = value
    
    if num_missing_section_settings > 0:
        logger.warning(f"WARNING: {num_missing_section_settings} section settings are missing for {element_id}")
    
    # Extract block settings for expanded format
    # In expanded format, blocks is a list, not a dict
    blocks_list = section_template_json.get("blocks", [])
    block_type_index_counter = defaultdict(int)
    
    # logger.info(f"Expanded format blocks count: {len(blocks_list)}")
    num_missing_block_settings = 0
    num_found_block_settings = 0
    
    for block in blocks_list:
        block_type = block.get("type", None)
        assert block_type is not None, f"Block missing type: {block}"
        
        # Get block ID from expanded format
        block_id = block.get("id", None)
        assert block_id is not None, f"Block missing id: {block}"
        
        block_index = block_type_index_counter[block_type]
        block_type_index_counter[block_type] += 1
        
        # Check if this block has settings for our element
        element_block_settings = {}
        if block_type in element_section_and_block_settings['blocks']:
            for setting_id in element_section_and_block_settings['blocks'][block_type]:
                value = block.get("settings", {}).get(setting_id)
                if value is None:
                    num_missing_block_settings += 1
                    element_block_settings[setting_id] = "_WWAI_MISSING_BLOCK_SETTING_"
                else:
                    num_found_block_settings += 1
                    element_block_settings[setting_id] = value
        
        if element_block_settings:
            address = BlockAddress(block_type=block_type, block_index=block_index, block_id=block_id)
            template_block_settings.append(
                TemplateBlockSettings(address=address, values=element_block_settings)
            )

    # logger.info(f"Settings: Found / Missing: {num_found_section_settings} / {num_missing_section_settings}")
    # logger.info(f"Block settings: Found / Missing: {num_found_block_settings} / {num_missing_block_settings}")

    return SectionAndBlockSettings(
        section_settings=section_settings,
        template_block_settings=template_block_settings
    )