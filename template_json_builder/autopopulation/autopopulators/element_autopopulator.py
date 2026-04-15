"""
ElementAutopopulator handles autopopulation for individual elements within a section.
"""

from typing import Dict, Optional, Any, List, Tuple
from template_json_builder.models.schema_and_code import element_level_properties
from template_json_builder.models.autopop_dataclasses.section_autopopulation import (
    ElementTemplateJsonGeneration,
    SectionAndBlockSettings
)
from template_json_builder.models.schema_and_code.element_level_properties import AutopopulationModuleTypes, ElementPropertyInfo
from template_json_builder.autopopulation.autopopulators.utils import ModuleMerger, ModuleSplitter
from template_json_builder.autopopulation.autopopulators.validation_utils import validate_generated_settings_structure
from template_json_builder.autopopulation.autopopulators.copy_utils import deep_copy_settings
from template_json_builder.models.autopop_dataclasses.pipeline_dataclasses import ElementModuleLevelContext, ElementAgentContext
from template_json_builder.autopopulation.autopopulators.module_registry.module_registry import ModuleRegistry
from template_json_builder.autopopulation.utils.settings_value_extractor import extract_font_size_from_settings, extract_max_character_length_from_settings, extract_max_word_count_from_settings
from template_json_builder.autopopulation.utils.media_metadata_converter import convert_media_dims_to_metadata
from template_json_builder.models.autopop_dataclasses.prompt_spec.prompt_dataclasses_media import Device, MediaDeviceSpecificMetadata


def are_settings_empty(settings: SectionAndBlockSettings) -> bool:
    """
    Check if both section_settings and template_block_settings are empty.
    
    Returns:
        bool: True if both settings are empty, False otherwise
    """
    return not (bool(settings.section_settings) or bool(settings.template_block_settings))


class ElementAutopopulator:
    """
    Handles autopopulation for individual elements within a section.
    """
    
    def __init__(
        self, 
        element: ElementTemplateJsonGeneration, 
        section_id: str,
        providers: Dict[str, Any],
        module_registry: ModuleRegistry = None,
        enforce_data_exists: bool = True
    ):
        # The id of section, of which element is a part of.
        self.section_id = section_id

        self.providers = providers
        self.module_registry = module_registry
        self.enforce_data_exists = enforce_data_exists
        # Store module settings and props by module type
        self.module_type_to_module_settings: Dict[str, Optional[SectionAndBlockSettings]] = {
            module_type.value: None 
            for module_type in AutopopulationModuleTypes
        }
        # Store element properties by module type (basis what properties are populated by each module)
        self.module_type_to_props: Dict[str, Optional[List[ElementPropertyInfo]]] = {
            module_type.value: []
            for module_type in AutopopulationModuleTypes
        }

        # Store populated module settings
        self.populated_module_settings = {}

        # Initialize splitter and merger.
        self.module_merger = ModuleMerger()
        self.module_splitter = ModuleSplitter()
        
        # Store the element as well and extra its metadata for easy access.
        self.element = element
        self.element_id = element.codegen.element_data.element_id
        self.block_type = element.codegen.element_data.block_type
        self.element_type = self._get_element_type(element)

        # Store the element semantic metadata. This is inferred at section level 
        # and passed down to element level. We will use this to get the brand style pack.
        self.element_semantic_metadata = {}


    def populate_element_semantic_metadata(self, element_semantic_metadata: Dict[str, Any]):
        """
        Populate the element semantic metadata.
        """
        self.element_semantic_metadata = element_semantic_metadata
    
    
    def _get_section_id_lookup_key(self) -> str:
        layout_parents_info_metadata = self.providers.get("layout_parents_info_metadata", None)
        if not layout_parents_info_metadata:
            raise ValueError("Layout parents info metadata provider not found")
        section_id_lookup_key = layout_parents_info_metadata.get_section_id_lookup_key(
            self.section_id
        )
        return section_id_lookup_key

    def _get_parent_element_key(self) -> Tuple[str, str]:
        """
        Get the parent element key.
        """
        if self.enforce_data_exists:
            layout_parents_info_metadata = self.providers.get("layout_parents_info_metadata", None)
            if not layout_parents_info_metadata:
                raise ValueError("Layout parents info metadata provider not found")
            return layout_parents_info_metadata.get_parent_key(
                self._get_section_id_lookup_key(), 
                self.element_id, 
                self.block_type if self.block_type else 'wwai_base_settings'
            )
        else:
            try:
                layout_parents_info_metadata = self.providers.get("layout_parents_info_metadata", None)
                if not layout_parents_info_metadata:
                    raise ValueError("Layout parents info metadata provider not found")
                parent_id, parent_block_type = layout_parents_info_metadata.get_parent_key(
                    self._get_section_id_lookup_key(), 
                    self.element_id, 
                    self.block_type if self.block_type else 'wwai_base_settings'
                )
                # Return default values if None is returned
                return (parent_id if parent_id is not None else 'N/A', 
                       parent_block_type if parent_block_type is not None else 'N/A')
            except Exception:
                return ('N/A', 'N/A')

    def _get_media_metadata_with_fallback(self) -> Optional[Any]:
        """
        Retrieve media dimensions and convert to metadata with optional fallback.
        
        Returns:
            Media metadata object or None if metadata unavailable (in lenient mode)
        """
        if self.enforce_data_exists:
            # Fail fast - let exceptions propagate
            image_dimensions_metadata = self.providers.get("image_dimensions_metadata", None)
            if not image_dimensions_metadata:
                raise ValueError("Image dimensions metadata provider not found")
            media_dims = image_dimensions_metadata.get_target_dimensions(
                section_id=self._get_section_id_lookup_key(),
                element_id=self.element_id,
                block_type=self.block_type if self.block_type else 'wwai_base_settings'
            )
            return convert_media_dims_to_metadata(media_dims)
        else:
            # Graceful degradation - return None on error
            try:
                image_dimensions_metadata = self.providers.get("image_dimensions_metadata", None)
                if not image_dimensions_metadata:
                    raise ValueError("Image dimensions metadata provider not found")
                media_dims = image_dimensions_metadata.get_target_dimensions(
                    section_id=self._get_section_id_lookup_key(),
                    element_id=self.element_id,
                    block_type=self.block_type if self.block_type else 'wwai_base_settings'
                )
                return convert_media_dims_to_metadata(media_dims)
            except Exception:
                media_metadata = {}
                media_metadata[Device.DESKTOP] = MediaDeviceSpecificMetadata(
                    width=400,
                    height=400,
                    source='NA'
                )
                media_metadata[Device.MOBILE] = MediaDeviceSpecificMetadata(
                    width=400,
                    height=400,
                    source='NA'
                )
                return media_metadata

    def _build_element_agent_context_string(
        self, 
        element_id: str, 
        block_type: Optional[str],
        element_type: str, 
        module_name: str,
        module_settings: Optional[SectionAndBlockSettings]
    ) -> str:
        """
        Build element-level agent context for a specific module.
        """
        block_size = -1
        if block_type is not None:
            # if module_name in [
            #     AutopopulationModuleTypes.CONTENT_IMAGE.value, AutopopulationModuleTypes.CONTENT_VIDEO.value, 
            #     AutopopulationModuleTypes.CONTENT_TEXT.value, AutopopulationModuleTypes.CONTENT_PRODUCT.value   ,
            # ]:
            # assert len(list(module_settings.section_settings.keys())) == 0, "Section setting should be empty when block type is defined."
            
            # Lets populate the block size for this block type.
            assert block_type != "wwai_base_settings", "block type cannot be wwai_base_settings"
            block_size = len(module_settings.template_block_settings)
        
        (parent_element_id, parent_block_type) = self._get_parent_element_key()
        element_context = ElementAgentContext(
            parent_element_id=parent_element_id, 
            parent_element_block_type=parent_block_type,
            block_size=block_size
        )
        if element_type in [
            element_level_properties.ElementType.TEXT.value,
            element_level_properties.ElementType.BUTTON.value,
            element_level_properties.ElementType.LINK.value,
        ] and module_name == AutopopulationModuleTypes.CONTENT_TEXT.value:
            element_context.max_character_count = extract_max_character_length_from_settings(
                module_settings
            )
            element_context.max_word_count = extract_max_word_count_from_settings(
                module_settings
            )
        elif element_type == element_level_properties.ElementType.IMAGE.value:
            if module_name == AutopopulationModuleTypes.CONTENT_IMAGE.value:
                element_context.media_metadata = self._get_media_metadata_with_fallback()

        elif element_type == element_level_properties.ElementType.VIDEO.value:
            if module_name == AutopopulationModuleTypes.CONTENT_VIDEO.value:
                element_context.media_metadata = self._get_media_metadata_with_fallback()
        else:
            pass
        return element_context


    def build_element_module_context(self, module_name: str) -> ElementModuleLevelContext:
        """
        Build element-level context for a specific module.
        """
        module_settings=self.get_module_settings(module_name)

        if module_settings is None:
            return None

        # If both section and template block settings are absent, we don't need to autopopulate this element.
        # with the given module name.
        if are_settings_empty(module_settings):
            return None

        codegen = self.element.codegen
        element_properties = self.module_type_to_props[module_name]

        # if module_name == AutopopulationModuleTypes.STYLING_MODULE.value:
        #     codegen = self.element.codegen
        #     element_properties = self.module_type_to_props[module_name] 
        # else:
        #     codegen = None
        #     element_properties = None

        return ElementModuleLevelContext(
            element_id=self.element_id,
            block_type=self.block_type,
            element_type=self.element_type,
            module_name=module_name,
            module_settings=module_settings,
            element_semantic_metadata=self.element_semantic_metadata,
            element_codegen_config=codegen,
            element_properties=element_properties,
            element_agent_context=self._build_element_agent_context_string(
                self.element_id, 
                self.block_type,
                self.element_type, 
                module_name,
                module_settings
            ),
            section_id=self.section_id,
        )

    def _build_element_semantic_name_inference_agent_context_string(
        self, 
        element_id: str, 
        element_type: str,
        block_type: Optional[str],
        font_size_setting: Optional[SectionAndBlockSettings]
    ) -> str:
        """
        Build element-level agent context for a specific module.
        """
        (parent_element_id, parent_block_type) = self._get_parent_element_key()        
        font_size = extract_font_size_from_settings(font_size_setting) if font_size_setting else -1
        assert font_size is not None

        element_context = ElementAgentContext(
            parent_element_id=parent_element_id, 
            parent_element_block_type=parent_block_type,
            reference_font_size=font_size
        )

        return element_context


    def build_element_semantic_name_inference_module_context(self) -> ElementModuleLevelContext:
        """
        Build element-level context for a specific module.
        """
        # Get all styling level settings for this element.
        module_settings=self.get_module_settings(AutopopulationModuleTypes.STYLING_MODULE.value)
        if module_settings is None:
            return None
        
        # If both section and template block settings are absent, we don't need to autopopulate this element.
        # with the given module name.
        if not module_settings.section_settings and not module_settings.template_block_settings:
            return None

        # If styling settings are present, we need to build the element context for semantic name inference.
        
        assert self.element_type in [
            element_level_properties.ElementType.TEXT.value, 
            element_level_properties.ElementType.BUTTON.value,
            element_level_properties.ElementType.LINK.value,
            element_level_properties.ElementType.INPUT.value,
            element_level_properties.ElementType.CHECKBOX.value,
            element_level_properties.ElementType.DROPDOWN.value,
        ], f"Element type {self.element_type} not supported for semantic name inference"
        
        font_size_setting = self.get_module_settings(
            AutopopulationModuleTypes.LAYOUT_FONT_SIZE.value
        )
        return ElementModuleLevelContext(
            element_id=self.element_id,
            block_type=self.block_type,
            element_type=self.element_type,
            module_name=AutopopulationModuleTypes.SEMANTIC_NAME.value,
            module_settings=None,
            element_agent_context=self._build_element_semantic_name_inference_agent_context_string(
                self.element_id, 
                self.block_type,
                self.element_type,
                font_size_setting
            ),
            section_id=self.section_id,
        )



    def _get_element_type(self, element: ElementTemplateJsonGeneration) -> str:
        """
        Helper method to get element type safely.
        """
        if hasattr(element.codegen.element_data, 'element_info') and element.codegen.element_data.element_info:
            return element.codegen.element_data.element_info.element_type
        elif element.codegen.is_control_variable:
            return "control_variable"
        else:
            assert False, f"Element type not found for element {element.codegen.element_data.element_id}"
    
    
    def build_module_settings(self):
        """
        Stage 1: Load module level settings by splitting settings by module type.
        
        Args:
            element: The element to process
        """
        
        # Control variables don't have module settings
        if self.element.codegen.is_control_variable:
            return

        self.module_type_to_module_settings, self.module_type_to_props = self.module_splitter.split_settings_by_module_type(
            self.element
        )


    def process_module_settings(self, element: ElementTemplateJsonGeneration):
        """
        Stage 2: Process existing module settings.
        Apply any preprocessing or validation to the split module settings.
        This could include cleaning data, applying business rules, etc.
        
        Args:
            element: The element to process
        """
        # TODO: Implement preprocessing and validation logic
        # For now, this is a placeholder
        pass
    

    def merge_module_settings(self, element: ElementTemplateJsonGeneration):
        """
        Merge the module settings into the element.
        """
        if element.codegen.is_control_variable:
            # Copy over the settings and return.
            element.generated_settings = deep_copy_settings(element.existing_settings)
            return

        # Merge all module responses into generated_settings
        element.generated_settings = self.module_merger.merge_module_responses(
            self.populated_module_settings
        )
        
        # Validate that the structure matches after merging
        validate_generated_settings_structure(element)

    
    def autopopulate_element_settings(self, element: ElementTemplateJsonGeneration):
        """
        Stage 4: Call populators and merge results.
        Actually call each module-specific populator and merge the results.
        
        Args:
            element: The element to process
        """
        if element.codegen.is_control_variable:
            # We dont autopopulate control variables. We just copy over the existing settings in a later stage.
            return
        
        element_type = self._get_element_type(element)
        
        # Get element-scope modules in priority order from registry
        element_modules = self.module_registry.get_element_modules()
                
        for module_entry in element_modules:
            module_name = module_entry.module.value
            element_module_context = self.build_element_module_context(module_name)
                        
            # There aren't any relevant module settings to populate.
            if element_module_context is None:
                continue
            
            # Use the populator from registry (for now, still using hardcoded populator_map)
            # Later phases will use module_entry.populator_cls
            populator = module_entry.populator_cls(module_entry.module.value)
            populated_module_settings = populator.populate_module_settings(
                element_module_context,
                self.providers
            )
            self.populate_module_settings(module_name, populated_module_settings)


    def populate_module_settings(self, module_name: str, module_settings: SectionAndBlockSettings):
        """
        Set module settings for a specific module type.
        This can be called from section level to set module settings for all elements.
        
        Args:
            module_name: The name of the module (e.g., 'styling', 'layout', 'designer')
            module_settings: The settings to set for this module
        """
        assert module_name not in [AutopopulationModuleTypes.SEMANTIC_NAME.value], "Semantic name module settings should not be populated at element level. It should call metadata function."
        self.populated_module_settings[module_name] = module_settings


    def get_module_settings(self, module_name: str) -> Optional[SectionAndBlockSettings]:
        """
        Get module settings for a specific module type.
        
        Args:
            module_name: The name of the module
            
        Returns:
            The module settings or None if not set
        """
        return self.module_type_to_module_settings.get(module_name)
    

    def has_module_settings(self, module_name: str) -> bool:
        """
        Check if module settings exist for a specific module type.
        
        Args:
            module_name: The name of the module
            
        Returns:
            True if module settings exist, False otherwise
        """
        return module_name in self.module_type_to_module_settings and self.module_type_to_module_settings[module_name] is not None
