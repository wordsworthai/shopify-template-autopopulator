"""
Utility functions for deep copying settings in autopopulation.
"""

from template_json_builder.models.autopop_dataclasses.section_autopopulation import SectionAndBlockSettings, BlockAddress, TemplateBlockSettings


def deep_copy_settings(settings: SectionAndBlockSettings) -> SectionAndBlockSettings:
    """
    Create a deep copy of settings.
    
    Args:
        settings: Settings to copy
        
    Returns:
        Copied settings
    """
    # Deep copy section settings
    section_settings = settings.section_settings.copy() if settings.section_settings else {}
    
    # Deep copy template block settings
    template_block_settings = []
    if settings.template_block_settings:
        for block_setting in settings.template_block_settings:
            # Create new BlockAddress
            new_address = BlockAddress(
                block_type=block_setting.address.block_type,
                block_index=block_setting.address.block_index,
                block_id=block_setting.address.block_id
            )
            
            # Create new TemplateBlockSettings with deep copied values
            new_block_setting = TemplateBlockSettings(
                address=new_address,
                values=block_setting.values.copy() if block_setting.values else {}
            )
            template_block_settings.append(new_block_setting)
    
    return SectionAndBlockSettings(
        section_settings=section_settings,
        template_block_settings=template_block_settings
    )
