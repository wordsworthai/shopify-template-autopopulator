"""
Populator for default layout properties module settings.
"""

from .base_module_populator import ModulePopulator
from template_json_builder.models.autopop_dataclasses.section_autopopulation import SectionAndBlockSettings
from template_json_builder.models.autopop_dataclasses.pipeline_dataclasses import ElementModuleLevelContext
from typing import Dict, Any


_DEFAULT_LAYOUT_PROPERTIES = {
    "button": { 
        "line-height": "1.4",
        "letter-spacing": "none",
        "min-width": "120px",
        "padding-top": "12",
        "padding-bottom": "12",
        "padding-right": "24",
        "padding-left": "24",
        "margin-top": "8",
        "margin-bottom": "8"
    },
    "container": {
        "border-width": "0",
        "border-style": "solid",
        "border-radius": "0"
    },
    "icon": {
        "stroke-width": "0",
        "width": "24",
        "height": "24"
    },
    "image": {
        "aspect-ratio": "16/9",
        "object-fit": "cover",
        "border-radius": "8",
        "border-width": "0",
        "border-style": "none",
        "margin-top": "8",
        "margin-bottom": "8",
        "margin-left": "0",
        "margin-right": "0"
    },
    "link": {
        "text-transform": "none",
        "text-align": "left",
        "line-height": "1.4",
        "underline": "hover",
        "letter-spacing": "none"
    },
    "outer_container": {
        "max-width": "NA",
        "full_width_layout": "true"
    },
    "video": {
        "aspect-ratio": "16/9",
        "autoplay": False,
        "show_controls": True,
        "default_mute": True,
        "default_loop": False,
        "default_click": False,
        "border-style": "none",
        "border-radius": "8",
        "border-width": "0",
        "margin-top": "12",
        "margin-bottom": "12",
        "margin-left": "0",
        "margin-right": "0"
    },
    "star": {
        "width": "20",
        "height": "20"
    },
    "tag_container": {
        "border-radius": "4",
        "border-width": "0",
        "border-style": "solid"
    },
    "text": {
        "letter-spacing": "none",
        "line-height": "1.6",
        "text-align": "left"
    }
}

class DefaultLayoutPropertiesPopulator(ModulePopulator):
    """
    Populator for default layout properties module settings.
    """
    
    def __init__(self, module_name: str):
        super().__init__()
        self.module_name = module_name
    
    def _get_setting_key(self, element_id: str, property_name: str, device: str = None) -> str:
        """
        Generate setting key from element_id, property_name, and optional device.
        Converts property-name to property_name format.
        """
        # Convert property name: line-height -> line_height
        property_key = property_name.replace('-', '_')
        
        if device:
            return f"{element_id}_{property_key}_{device}"
        return f"{element_id}_{property_key}"
    
    def _map_setting_to_property(self, setting_key: str, element_type: str) -> str:
        """
        Map a setting key to a property name by checking which property name
        is fully contained in the setting key.
        
        Args:
            setting_key: e.g., 'review_title_letter_spacing' or 'review_title_text_align_mobile'
            element_type: e.g., 'text', 'icon', 'button'
        
        Returns:
            Property name with hyphens (e.g., 'letter-spacing')
        """
        default_properties = _DEFAULT_LAYOUT_PROPERTIES.get(element_type, {})
        
        # Convert property names from hyphen to underscore format for matching
        for property_name in default_properties.keys():
            property_name_underscore = property_name.replace('-', '_')
            
            # Check if property name is contained in the setting key
            if property_name_underscore in setting_key:
                return property_name
        
        # If no mapping found, assert false
        assert False, f"Could not map setting key '{setting_key}' to any property in element type '{element_type}'. Available properties: {list(default_properties.keys())}"
    
    def populate_module_settings(
        self, 
        element_module_context: ElementModuleLevelContext,
        providers: Dict[str, Any]
    ) -> SectionAndBlockSettings:
        """
        Populate default layout properties module settings.
        Uses the _DEFAULT_LAYOUT_PROPERTIES dictionary to set default values.
        """
        element_type = element_module_context.element_type
        
        # Get default properties for this element type
        default_properties = _DEFAULT_LAYOUT_PROPERTIES.get(element_type, {})
        
        # Start with a copy of existing settings
        updated_settings = self._copy_settings(element_module_context.module_settings)
        
        # Update section settings with defaults
        for setting_key in updated_settings.section_settings.keys():
            # Map the setting key to a property name
            property_name = self._map_setting_to_property(setting_key, element_type)
            
            # Get the default value for this property
            default_value = default_properties[property_name]
            
            # Update the setting with the default value
            updated_settings.section_settings[setting_key] = default_value
        
        # Update block settings with defaults
        for block_settings in updated_settings.template_block_settings:
            for setting_key in block_settings.values.keys():
                # Map the setting key to a property name
                property_name = self._map_setting_to_property(setting_key, element_type)
                
                # Get the default value for this property
                default_value = default_properties[property_name]
                
                # Update the setting with the default value
                block_settings.values[setting_key] = default_value
        
        return updated_settings


class DefaultLayoutFontSizePropertiesPopulator(ModulePopulator):
    """
    Populator for default layout font size properties module settings.
    Uses semantic metadata to determine appropriate font sizes.
    """
    
    # Font size mapping based on semantic name
    SEMANTIC_FONT_SIZES = {
        "main_heading": 42.0,
        "section_heading": 28.0,
        "subheading": 20.0,
        "body_text": 16.0,
        "auxillary_text": 14.0,
        "product_title": 22.0,
        "product_price": 20.0,
        "product_review": 14.0,
        "product_price_compare": 16.0
    }
    
    def __init__(self, module_name: str):
        super().__init__()
        self.module_name = module_name
    
    def _get_font_size(self, element_module_context: ElementModuleLevelContext) -> float:
        """
        Get font size based on semantic metadata, or random value as fallback.
        """
        # Check if semantic metadata exists and has semantic_name
        if (element_module_context.element_semantic_metadata and 
            'semantic_name' in element_module_context.element_semantic_metadata):
            
            semantic_name = element_module_context.element_semantic_metadata['semantic_name']
            
            # Return mapped font size if semantic name is found
            if semantic_name in self.SEMANTIC_FONT_SIZES:
                return self.SEMANTIC_FONT_SIZES[semantic_name]
            else:
                if element_module_context.element_type == "text":
                    assert False, f"Semantic name not found in SEMANTIC_FONT_SIZES, semantic_name: {semantic_name}"
        
        # Fallback to random font size between 10 and 16
        # return float(random.randint(10, 16))
        return 18.0
    
    def populate_module_settings(
        self, 
        element_module_context: ElementModuleLevelContext,
        providers: Dict[str, Any]
    ) -> SectionAndBlockSettings:
        """
        Populate font size settings based on semantic metadata.
        """
        # Get the appropriate font size for this element
        font_size = self._get_font_size(element_module_context)
        
        # Start with a copy of existing settings
        updated_settings = self._copy_settings(element_module_context.module_settings)
        
        # Update section settings with the determined font size
        for setting_key in updated_settings.section_settings.keys():
            updated_settings.section_settings[setting_key] = font_size
        
        # Update block settings with the determined font size
        for block_settings in updated_settings.template_block_settings:
            for setting_key in block_settings.values.keys():
                block_settings.values[setting_key] = font_size
        
        return updated_settings