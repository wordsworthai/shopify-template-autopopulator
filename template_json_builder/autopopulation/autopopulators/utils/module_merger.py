"""
Merger for combining responses from different module populators.
"""

from typing import Dict, Optional
from template_json_builder.models.autopop_dataclasses.section_autopopulation import SectionAndBlockSettings


class ModuleMerger:
    """
    Merges responses from different module populators into a single SectionAndBlockSettings.
    """
    
    def __init__(self):
        pass
    
    def merge_module_responses(
        self, 
        module_responses: Dict[str, Optional[SectionAndBlockSettings]]
    ) -> SectionAndBlockSettings:
        """
        Merge responses from all modules into a single SectionAndBlockSettings.
        
        Args:
            module_responses: Dictionary mapping module names to their populated settings
            
        Returns:
            Merged settings from all modules
        """
        merged_section_settings = {}
        merged_block_settings = []
        
        # Merge section settings from all modules
        for module_name, module_settings in module_responses.items():
            if module_settings and module_settings.section_settings:
                merged_section_settings.update(module_settings.section_settings)
        
        # Merge block settings from all modules
        # We need to group by block address to avoid duplicates
        blocks_by_address = {}
        
        for module_name, module_settings in module_responses.items():
            if module_settings and module_settings.template_block_settings:
                for block_setting in module_settings.template_block_settings:
                    # Create a unique key for each block
                    address_key = (
                        block_setting.address.block_type,
                        block_setting.address.block_index,
                        block_setting.address.block_id
                    )
                    
                    if address_key not in blocks_by_address:
                        blocks_by_address[address_key] = block_setting
                    else:
                        # Merge values from this module into existing block
                        existing_block = blocks_by_address[address_key]
                        # Create a new dict to avoid in-place mutation
                        merged_values = existing_block.values.copy()
                        merged_values.update(block_setting.values)
                        existing_block.values = merged_values
        
        # Convert back to list
        merged_block_settings = list(blocks_by_address.values())
        
        return SectionAndBlockSettings(
            section_settings=merged_section_settings,
            template_block_settings=merged_block_settings
        )
