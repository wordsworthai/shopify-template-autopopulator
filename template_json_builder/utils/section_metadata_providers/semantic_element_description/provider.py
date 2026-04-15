"""
Semantic Element Description Provider

This provider uses the structure JSON mapping to provide easy access to semantic element descriptions
by type and name. It fetches the mapping from the database and exposes type-specific methods.
"""

from typing import Optional, Dict, Any, List
import logging
from template_json_builder.models.autopop_dataclasses.prompt_spec.brand_palette import (
    TextRole, ButtonVariant, AuxColorRole, FontColorRole
)

logger = logging.getLogger(__name__)


class SemanticElementDescriptionProvider:
    """
    Provider for accessing semantic element descriptions from structure JSON mapping.
    
    This provider fetches the structure JSON mapping from the database and provides
    type-specific methods to get descriptions for semantic element names.
    """
    
    def __init__(self, structure_mapping_response: Dict[str, Any]):
        """
        Initialize the provider with structure mapping response.
        
        Args:
            structure_mapping_response: Response from fonts_and_styles_utils.get_structure_json_mapping()
        """
        self.structure_mapping_response = structure_mapping_response
        self.mapping = structure_mapping_response.get('mapping', {})
        self.success = structure_mapping_response.get('success', False)
        
        # Validate enum keys exist in mapping
        self.validation_results = self._validate_enum_keys()
        
        if not self.success:
            logger.warning("⚠️ SemanticElementDescriptionProvider initialized with failed response")
        else:
            logger.info(f"✅ SemanticElementDescriptionProvider initialized with {len(self.mapping)} field types")
            self._log_validation_results()
    
    def get_text_semantic_name_description(self, semantic_name: str) -> Optional[str]:
        """
        Get description for a text semantic element name.
        
        Args:
            semantic_name: The semantic name of the text element (e.g., "main_heading", "section_heading")
            
        Returns:
            Description string if found, None otherwise
        """
        return self._get_description_by_type_and_name("text", semantic_name)
    
    def get_button_semantic_name_description(self, semantic_name: str) -> Optional[str]:
        """
        Get description for a button semantic element name.
        
        Args:
            semantic_name: The semantic name of the button element
            
        Returns:
            Description string if found, None otherwise
        """
        return self._get_description_by_type_and_name("button", semantic_name)
    
    def get_font_color_semantic_name_description(self, semantic_name: str) -> Optional[str]:
        """
        Get description for a font color semantic element name.
        
        Args:
            semantic_name: The semantic name of the font color element (e.g., "dominant_color_1")
            
        Returns:
            Description string if found, None otherwise
        """
        return self._get_description_by_type_and_name("font_color", semantic_name)
    
    def get_auxillary_element_color_semantic_name_description(self, semantic_name: str) -> Optional[str]:
        """
        Get description for an auxiliary element color semantic name.
        
        Args:
            semantic_name: The semantic name of the auxiliary element color
            
        Returns:
            Description string if found, None otherwise
        """
        return self._get_description_by_type_and_name("auxillary_element_color", semantic_name)
    
    def _get_description_by_type_and_name(self, field_type: str, semantic_name: str) -> Optional[str]:
        """
        Internal method to get description by field type and semantic name.
        
        Args:
            field_type: The type of field (text, button, font_color, etc.)
            semantic_name: The semantic name of the element
            
        Returns:
            Description string if found, None otherwise
        """
        if not self.success:
            logger.warning(f"⚠️ Cannot get description - provider not successfully initialized")
            return None
        
        field_type_mapping = self.mapping.get(field_type, {})
        description = field_type_mapping.get(semantic_name)
        
        if description is None:
            logger.warning(f"⚠️ No description found for {field_type}.{semantic_name}")
        else:
            logger.debug(f"✅ Found description for {field_type}.{semantic_name}: {description}")
        
        return description
    
    def get_all_available_names_by_type(self, field_type: str) -> list:
        """
        Get all available semantic names for a specific field type.
        
        Args:
            field_type: The type of field (text, button, font_color, etc.)
            
        Returns:
            List of available semantic names for the field type
        """
        if not self.success:
            return []
        
        field_type_mapping = self.mapping.get(field_type, {})
        return list(field_type_mapping.keys())
    
    def get_all_field_types(self) -> list:
        """
        Get all available field types.
        
        Returns:
            List of available field types
        """
        if not self.success:
            return []
        
        return list(self.mapping.keys())
    
    def is_initialized_successfully(self) -> bool:
        """
        Check if the provider was initialized successfully.
        
        Returns:
            True if initialized successfully, False otherwise
        """
        return self.success
    
    def _validate_enum_keys(self) -> Dict[str, Dict[str, Any]]:
        """
        Validate that all enum keys exist in the structure JSON mapping.
        
        Returns:
            Dict with validation results for each enum type
        """
        validation_results = {
            "text": {"valid": True, "missing": [], "extra": []},
            "button": {"valid": True, "missing": [], "extra": []},
            "font_color": {"valid": True, "missing": [], "extra": []},
            "auxillary_element_color": {"valid": True, "missing": [], "extra": []}
        }
        
        if not self.success:
            return validation_results
        
        # Validate TextRole enum keys
        text_mapping = self.mapping.get("text", {})
        text_enum_values = [role.value for role in TextRole]
        text_mapping_keys = list(text_mapping.keys())
        
        missing_text = [key for key in text_enum_values if key not in text_mapping_keys]
        extra_text = [key for key in text_mapping_keys if key not in text_enum_values]
        
        validation_results["text"]["missing"] = missing_text
        validation_results["text"]["extra"] = extra_text
        validation_results["text"]["valid"] = len(missing_text) == 0
        
        # Validate ButtonVariant enum keys
        button_mapping = self.mapping.get("button", {})
        button_enum_values = [variant.value for variant in ButtonVariant]
        button_mapping_keys = list(button_mapping.keys())
        
        missing_button = [key for key in button_enum_values if key not in button_mapping_keys]
        extra_button = [key for key in button_mapping_keys if key not in button_enum_values]
        
        validation_results["button"]["missing"] = missing_button
        validation_results["button"]["extra"] = extra_button
        validation_results["button"]["valid"] = len(missing_button) == 0
        
        # Validate FontColorRole enum keys
        font_color_mapping = self.mapping.get("font_color", {})
        font_color_enum_values = [role.value for role in FontColorRole]
        font_color_mapping_keys = list(font_color_mapping.keys())
        
        missing_font_color = [key for key in font_color_enum_values if key not in font_color_mapping_keys]
        extra_font_color = [key for key in font_color_mapping_keys if key not in font_color_enum_values]
        
        validation_results["font_color"]["missing"] = missing_font_color
        validation_results["font_color"]["extra"] = extra_font_color
        validation_results["font_color"]["valid"] = len(missing_font_color) == 0
        
        # Validate AuxColorRole enum keys
        aux_color_mapping = self.mapping.get("auxillary_element_color", {})
        aux_color_enum_values = [role.value for role in AuxColorRole]
        aux_color_mapping_keys = list(aux_color_mapping.keys())
        
        missing_aux_color = [key for key in aux_color_enum_values if key not in aux_color_mapping_keys]
        extra_aux_color = [key for key in aux_color_mapping_keys if key not in aux_color_enum_values]
        
        validation_results["auxillary_element_color"]["missing"] = missing_aux_color
        validation_results["auxillary_element_color"]["extra"] = extra_aux_color
        validation_results["auxillary_element_color"]["valid"] = len(missing_aux_color) == 0
        
        return validation_results
    
    def _log_validation_results(self):
        """Log validation results for debugging."""
        for field_type, results in self.validation_results.items():
            if results["valid"]:
                logger.info(f"✅ {field_type}: All enum keys validated successfully")
            else:
                if results["missing"]:
                    logger.warning(f"SemanticElementDescriptionProvider ⚠️ {field_type}: Missing enum keys: {results['missing']}")
                if results["extra"]:
                    logger.info(f"SemanticElementDescriptionProvider ℹ️ {field_type}: Extra keys in mapping: {results['extra']}")
    
    def get_validation_results(self) -> Dict[str, Dict[str, Any]]:
        """
        Get validation results for all enum types.
        
        Returns:
            Dict with validation results for each field type
        """
        return self.validation_results
    
    def is_validation_successful(self) -> bool:
        """
        Check if all enum validations passed.
        
        Returns:
            True if all validations passed, False otherwise
        """
        return all(results["valid"] for results in self.validation_results.values())
    
    def get_missing_keys_summary(self) -> Dict[str, List[str]]:
        """
        Get summary of missing keys by field type.
        
        Returns:
            Dict mapping field type to list of missing keys
        """
        return {
            field_type: results["missing"] 
            for field_type, results in self.validation_results.items() 
            if results["missing"]
        }