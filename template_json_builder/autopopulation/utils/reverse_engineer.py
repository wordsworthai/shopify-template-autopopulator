"""
Reverse engineering utilities for converting dataclasses back to Shopify template JSON.
"""

from template_json_builder.models.autopop_dataclasses.section_autopopulation import (
    SectionTemplateJsonGeneration, 
    BlockAddress
)


def find_or_create_block(
    blocks: dict, 
    block_address: BlockAddress
) -> dict:
    """
    Find or create a block in the blocks dictionary.
    
    Args:
        blocks: Dictionary of blocks with block_id as keys
        block_address: The block address to find or create
        
    Returns:
        The found or newly created block dictionary
    """
    # For now, use block_type as the key (assuming one block per type)
    # In the future, we might need to handle multiple blocks of the same type
    block_key = block_address.block_id
    
    if block_key not in blocks:
        blocks[block_key] = {
            "type": block_address.block_type,
            "settings": {}
        }
    
    return blocks[block_key]


def reverse_template_generation_to_json(
    section_template: SectionTemplateJsonGeneration
) -> dict:
    """
    Reverse engineer a SectionTemplateJsonGeneration back to Shopify template JSON format.
    
    This function creates the template JSON structure that matches the original format:
    - settings: {"setting_id": "value"} (dictionary)
    - blocks: {"block_id": {"type": "type", "settings": {...}}} (dictionary)
    - block_order: ["block_id"] (array)
    
    Args:
        section_template: The parsed section template to reverse engineer
        
    Returns:
        Dictionary representing the Shopify template JSON structure
    """
    section_json = {
        "type": section_template.section_type,
        "name": section_template.section_name,
        "settings": {},
        "blocks": {},
        "block_order": []
    }
    
    def set_setting_value(target_dict: dict, setting_id: str, value: any) -> None:
        """
        Set a setting value only if it's not a missing placeholder.
        
        Args:
            target_dict: Dictionary to set the value in (settings or block settings)
            setting_id: The setting ID
            value: The value to set
        """
        # Filter out both section and block missing placeholders
        if value not in ["_WWAI_MISSING_SECTION_SETTING_", "_WWAI_MISSING_BLOCK_SETTING_"]:
            target_dict[setting_id] = value
    
    def extract_value_from_extras(extras_data: any, setting_id: str, is_block_setting: bool = False) -> any:
        """
        Extract a value from extras template JSON data.
        
        Args:
            extras_data: The extras template JSON data
            setting_id: The setting ID to extract
            is_block_setting: Whether this is a block setting
            
        Returns:
            The extracted value or empty string if not found
        """
        if not extras_data:
            return ""
        
        if is_block_setting:
            source_data = getattr(extras_data, 'template_block_settings', None)
        else:
            source_data = getattr(extras_data, 'section_settings', None)
        
        if not source_data:
            return ""
        
        if isinstance(source_data, dict):
            return source_data.get(setting_id, "")
        else:
            # If it's a list, search for the setting
            for setting in source_data:
                if hasattr(setting, 'setting_id') and setting.setting_id == setting_id:
                    return getattr(setting, 'value', "")
            return ""
    
    # Process section-level settings from elements
    for element in section_template.elements:
        # Add section settings from this element
        if element.existing_settings.section_settings:
            for setting_id, value in element.existing_settings.section_settings.items():
                set_setting_value(section_json["settings"], setting_id, value)
        
        # Add block settings from this element
        if element.existing_settings.template_block_settings:
            for block_setting in element.existing_settings.template_block_settings:
                # Find or create the block
                block = find_or_create_block(section_json["blocks"], block_setting.address)
                
                # Add the setting to the block
                for setting_id, value in block_setting.values.items():
                    set_setting_value(block["settings"], setting_id, value)
    
    # Add extra schema fields that weren't mapped to elements
    if section_template.section_extras_schema.section_fields:
        for setting_id in section_template.section_extras_schema.section_fields:
            value = extract_value_from_extras(
                section_template.section_extras_template_json, 
                setting_id, 
                is_block_setting=False
            )
            set_setting_value(section_json["settings"], setting_id, value)
    
    # Add extra block fields
    for block_setting in section_template.section_extras_template_json.template_block_settings:
        # Use the actual block address (with proper block_id)
        block = find_or_create_block(section_json["blocks"], block_setting.address)
        
        # Add the actual setting values
        for setting_id, value in block_setting.values.items():
            set_setting_value(block["settings"], setting_id, value)
    
    # Set block order from the template
    if section_template.block_order:
        section_json["block_order"] = [block_address.block_id for block_address in section_template.block_order]
    
    return section_json


def reverse_template_generation_to_expanded_json(
    section_template: SectionTemplateJsonGeneration
) -> dict:
    """
    Reverse engineer a SectionTemplateJsonGeneration back to EXPANDED template JSON format.
    
    This function creates the template JSON structure that matches the expanded format:
    - settings: {"setting_id": "value"} (dictionary)
    - blocks: [{"type": "type", "settings": {...}, "id": "...", "index": ...}] (list)
    - NO block_order (order is implicit in list)
    
    Args:
        section_template: The parsed section template to reverse engineer
        
    Returns:
        Dictionary representing the expanded template JSON structure
    """
    section_json = {
        "type": section_template.section_type,
        "name": section_template.section_name,
        "settings": {},
        "blocks": [],  # List instead of dict
        "id": section_template.id,
        "index": section_template.index
    }
    
    def set_setting_value(target_dict: dict, setting_id: str, value: any) -> None:
        """
        Set a setting value only if it's not a missing placeholder.
        
        Args:
            target_dict: Dictionary to set the value in (settings or block settings)
            setting_id: The setting ID
            value: The value to set
        """
        # Filter out both section and block missing placeholders
        if value not in ["_WWAI_MISSING_SECTION_SETTING_", "_WWAI_MISSING_BLOCK_SETTING_"]:
            target_dict[setting_id] = value
    
    def extract_value_from_extras(extras_data: any, setting_id: str, is_block_setting: bool = False) -> any:
        """
        Extract a value from extras template JSON data.
        
        Args:
            extras_data: The extras template JSON data
            setting_id: The setting ID to extract
            is_block_setting: Whether this is a block setting
            
        Returns:
            The extracted value or empty string if not found
        """
        if not extras_data:
            return ""
        
        if is_block_setting:
            source_data = getattr(extras_data, 'template_block_settings', None)
        else:
            source_data = getattr(extras_data, 'section_settings', None)
        
        if not source_data:
            return ""
        
        if isinstance(source_data, dict):
            return source_data.get(setting_id, "")
        else:
            # If it's a list, search for the setting
            for setting in source_data:
                if hasattr(setting, 'setting_id') and setting.setting_id == setting_id:
                    return getattr(setting, 'value', "")
            return ""
    
    # Track blocks by ID to avoid duplication
    blocks_by_id = {}
    
    # Process section-level settings from elements
    for element in section_template.elements:
        # Add section settings from this element
        if element.existing_settings.section_settings:
            for setting_id, value in element.existing_settings.section_settings.items():
                set_setting_value(section_json["settings"], setting_id, value)
        
        # Add block settings from this element
        if element.existing_settings.template_block_settings:
            for block_setting in element.existing_settings.template_block_settings:
                block_id = block_setting.address.block_id
                
                # Create or update block object for expanded format
                if block_id not in blocks_by_id:
                    blocks_by_id[block_id] = {
                        "type": block_setting.address.block_type,
                        "settings": {},
                        "id": block_id,
                    }
                
                # Add the setting to the block
                for setting_id, value in block_setting.values.items():
                    set_setting_value(blocks_by_id[block_id]["settings"], setting_id, value)
    
    # Add extra schema fields that weren't mapped to elements
    if section_template.section_extras_schema.section_fields:
        for setting_id in section_template.section_extras_schema.section_fields:
            value = extract_value_from_extras(
                section_template.section_extras_template_json, 
                setting_id, 
                is_block_setting=False
            )
            set_setting_value(section_json["settings"], setting_id, value)
    
    # Add extra block fields (merge with existing blocks if they exist)
    for block_setting in section_template.section_extras_template_json.template_block_settings:
        block_id = block_setting.address.block_id
        
        # Create or update block object for expanded format
        if block_id not in blocks_by_id:
            blocks_by_id[block_id] = {
                "type": block_setting.address.block_type,
                "settings": {},
                "id": block_id,
            }
        
        # Add the actual setting values
        for setting_id, value in block_setting.values.items():
            set_setting_value(blocks_by_id[block_id]["settings"], setting_id, value)
    
    # Convert blocks_by_id to list
    section_json["blocks"] = list(blocks_by_id.values())
    
    # NO block_order - order is implicit in the list
    
    return section_json
