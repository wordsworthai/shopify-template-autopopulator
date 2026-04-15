"""
Module splitter for dividing settings by module type.
"""

from typing import Dict, Optional, List, Tuple
from template_json_builder.models.autopop_dataclasses.section_autopopulation import SectionAndBlockSettings, ElementTemplateJsonGeneration
from template_json_builder.models.schema_and_code.element_level_properties import AutopopulationModuleTypes
from template_json_builder.autopopulation.autopopulators.element_level_populators.utils import element_property_schema_generation_utils
from template_json_builder.models.autopop_dataclasses.section_autopopulation import TemplateBlockSettings
from template_json_builder.models.schema_and_code.element_level_properties import ElementPropertyInfo, ElementType
from template_json_builder.models.autopop_dataclasses.section_autopopulation import BlockAddress
import logging
logger = logging.getLogger(__name__)

class ModuleSplitter:
    """
    Splits settings by module type.
    """
    
    def __init__(self):
        self.module_type_to_module_settings: Dict[str, Optional[SectionAndBlockSettings]] = {
            module_type.value: None 
            for module_type in AutopopulationModuleTypes
        }
        self.module_type_to_props: Dict[str, Optional[List[ElementPropertyInfo]]] = {
            module_type.value: [] 
            for module_type in AutopopulationModuleTypes
        }

    def split_settings_by_module_type(
        self, 
        element: ElementTemplateJsonGeneration
    ) -> Tuple[Dict[str, Optional[SectionAndBlockSettings]], Dict[str, Optional[List[ElementPropertyInfo]]]]:
        """
        Split settings by module type.
        
        Args:
            element: Element to split settings for
            
        Returns:
            Dictionary mapping module names to their split settings
        """
        assert not element.codegen.is_control_variable, "Only control variables are supported for now"
        
        # Initialize module settings
        self._initialize_module_settings()
        
        # Extract all properties into a mapping first
        property_field_name_to_property_settings = self._extract_property_settings(element)
        
        # Then map properties to modules and merge
        self._map_properties_to_modules_and_merge(property_field_name_to_property_settings, element)
        
        return self.module_type_to_module_settings, self.module_type_to_props
    

    def _initialize_module_settings(self) -> None:
        """Initialize all module settings with empty structures."""
        for module_name in self.module_type_to_module_settings.keys():
            self.module_type_to_module_settings[module_name] = SectionAndBlockSettings(
                section_settings={},
                template_block_settings=[]
            )
            self.module_type_to_props[module_name] = []
    
    def _extract_property_settings(
        self, 
        element: ElementTemplateJsonGeneration
    ) -> Dict[str, Tuple[ElementPropertyInfo, SectionAndBlockSettings]]:
        """
        Extract all properties into a mapping of property_field_name to (prop, property_settings).
        
        Returns:
            Dictionary mapping property field names to tuples of (property_info, extracted_settings)
        """
        property_field_name_to_property_settings = {}
        
        for prop in element.codegen.element_data.element_info.properties:
            if self._should_skip_property(element, prop):
                continue
            
            # Extract settings for this property
            property_settings = self._extract_single_property_settings(element, prop)
            property_field_name_to_property_settings[prop.property_field_name] = (prop, property_settings)
        
        return property_field_name_to_property_settings
    
    def _extract_single_property_settings(
        self, 
        element: ElementTemplateJsonGeneration, 
        prop: ElementPropertyInfo
    ) -> SectionAndBlockSettings:
        """
        Extract settings for a single property into SectionAndBlockSettings.
        
        Returns:
            SectionAndBlockSettings containing the property's values
        """
        block_type = element.codegen.element_data.block_type if element.codegen.element_data.block_type != 'wwai_base_settings' else None
        element_id = element.codegen.element_data.element_id
        should_css_be_defined_inside_block = element.codegen.element_data.should_css_be_defined_inside_block
        
        does_differ = prop.styles_info.differ_across_devices
        varies_across_blocks = prop.shopify_schema_info.varies_across_blocks
        device_list = element_property_schema_generation_utils.get_device_list(does_differ)
        
        # Determine if property should be in section or block settings
        should_create_in_section = self._should_create_in_section_settings(
            block_type, should_css_be_defined_inside_block, varies_across_blocks
        )
        
        section_settings = {}
        template_block_settings = []
        
        for device in device_list:
            open_field_name = element_property_schema_generation_utils.generate_open_field_id_for_element_property_for_device(
                element_id,
                prop,
                device=device
            )
            
            if should_create_in_section:
                # Look in section settings
                if open_field_name in element.existing_settings.section_settings:
                    section_settings[open_field_name] = element.existing_settings.section_settings[open_field_name]
            else:
                # Look in block settings
                for block_setting in element.existing_settings.template_block_settings:
                    if (block_setting.address.block_type == block_type and 
                        open_field_name in block_setting.values):
                        # Find or create block in our template_block_settings
                        block = self._find_or_create_block_by_address(
                            block_setting.address, template_block_settings
                        )
                        block.values[open_field_name] = block_setting.values[open_field_name]
        
        return SectionAndBlockSettings(
            section_settings=section_settings,
            template_block_settings=template_block_settings
        )
    
    def _should_create_in_section_settings(
        self, 
        block_type: Optional[str], 
        should_css_be_defined_inside_block: bool, 
        varies_across_blocks: bool
    ) -> bool:
        """Determine if a property should be created in section settings or block settings."""
        if block_type is not None:
            return not should_css_be_defined_inside_block and not varies_across_blocks
        else:
            # If block_type is None, then the open field is created inside the section setting
            return True
    
    def _should_skip_property(
        self, 
        element: ElementTemplateJsonGeneration, 
        prop: ElementPropertyInfo
    ) -> bool:
        """Check if a property should be skipped during processing."""
        add_content_open_field = element.codegen.element_data.add_content_open_field
        return element_property_schema_generation_utils.should_skip_property(
            element.codegen.element_data.element_info.element_type,
            prop.property_field_name,
            add_content_open_field
        )
    
    def _find_or_create_block_by_address(
        self, 
        address: BlockAddress, 
        blocks: List[TemplateBlockSettings]
    ) -> TemplateBlockSettings:
        """Find or create a block with the given address."""
        for block in blocks:
            if (block.address.block_type == address.block_type and
                block.address.block_index == address.block_index and
                block.address.block_id == address.block_id):
                return block
        
        # Create new block if none exists
        new_block = TemplateBlockSettings(address=address, values={})
        blocks.append(new_block)
        return new_block
    
    def _merge_property_settings(
        self, 
        target: SectionAndBlockSettings, 
        source: SectionAndBlockSettings
    ) -> None:
        """Merge source settings into target settings."""
        # Merge section settings
        target.section_settings.update(source.section_settings)
        
        # Merge block settings
        for source_block in source.template_block_settings:
            target_block = self._find_or_create_block_by_address(
                source_block.address, target.template_block_settings
            )
            target_block.values.update(source_block.values)
    
    def _map_properties_to_modules_and_merge(
        self, 
        property_field_name_to_property_settings: Dict[str, Tuple[ElementPropertyInfo, SectionAndBlockSettings]],
        element: ElementTemplateJsonGeneration
    ) -> None:
        """
        Map properties to modules and merge their settings.
        
        Args:
            property_field_name_to_property_settings: Mapping of property names to (prop, settings)
        """
        for property_field_name, (prop, property_settings) in property_field_name_to_property_settings.items():
            # Group by module
            module_name = prop.autopopulation_info.module
            # Determine the target module for saving settings
            target_module_name = module_name
            
            # If the original module is generic CONTENT, determine specific content type for saving
            if module_name == AutopopulationModuleTypes.CONTENT.value:
                if element.codegen.element_data.element_info.element_type == ElementType.TEXT.value:
                    target_module_name = AutopopulationModuleTypes.CONTENT_TEXT.value
                elif element.codegen.element_data.element_info.element_type == ElementType.IMAGE.value:
                    target_module_name = AutopopulationModuleTypes.CONTENT_IMAGE.value
                elif element.codegen.element_data.element_info.element_type == ElementType.VIDEO.value:
                    target_module_name = AutopopulationModuleTypes.CONTENT_VIDEO.value
                elif element.codegen.element_data.element_info.element_type == ElementType.PRODUCT.value:
                    target_module_name = AutopopulationModuleTypes.CONTENT_PRODUCT.value
                elif element.codegen.element_data.element_info.element_type in [
                    ElementType.BUTTON.value,
                    ElementType.LINK.value,
                ]:
                    target_module_name = AutopopulationModuleTypes.CONTENT_TEXT.value
                elif element.codegen.element_data.element_info.element_type == ElementType.HTML.value:
                    target_module_name = AutopopulationModuleTypes.CONTENT_HTML.value
                else:
                    target_module_name = AutopopulationModuleTypes.CONTENT_DEFAULT.value

            # If the original module is element_link_color, route to element_text_color (same FontColorRole logic)
            if module_name == AutopopulationModuleTypes.ELEMENT_LINK_COLOR.value:
                target_module_name = AutopopulationModuleTypes.ELEMENT_TEXT_COLOR.value

            if target_module_name not in self.module_type_to_module_settings:
                assert False, (f"Module {target_module_name} not found in module type mapping")

            # Merge the property settings into the module's settings
            self._merge_property_settings(
                self.module_type_to_module_settings[target_module_name], 
                property_settings
            )
            self.module_type_to_props[target_module_name].append(prop)