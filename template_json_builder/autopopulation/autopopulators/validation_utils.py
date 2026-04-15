"""
Validation utilities for autopopulation results.
"""

from template_json_builder.models.autopop_dataclasses.section_autopopulation import ElementTemplateJsonGeneration, SectionTemplateJsonGeneration
import logging

logger = logging.getLogger(__name__)

def validate_generated_settings_structure(element: ElementTemplateJsonGeneration):
    """
    Validate that generated_settings structure matches existing_settings structure.
    
    Args:
        element: The element to validate
    """
    if not element.generated_settings or not element.existing_settings:
        logger.warning(f"Warning: Missing settings for element {element.codegen.element_data.element_id}")
        return
    
    # Validate section settings structure
    existing_section_keys = set(element.existing_settings.section_settings.keys())
    generated_section_keys = set(element.generated_settings.section_settings.keys())
    
    if existing_section_keys != generated_section_keys:
        missing_keys = existing_section_keys - generated_section_keys
        extra_keys = generated_section_keys - existing_section_keys
        logger.error(f"Error: Section settings mismatch for element {element.codegen.element_data.element_id}")
        logger.error(f"  Missing keys: {missing_keys}")
        logger.error(f"  Extra keys: {extra_keys}")
        assert False, f"Section settings structure mismatch for element {element.codegen.element_data.element_id}"
    
    # Validate block settings structure
    existing_block_count = len(element.existing_settings.template_block_settings)
    generated_block_count = len(element.generated_settings.template_block_settings)
    
    if existing_block_count != generated_block_count:
        logger.error(f"Error: Block count mismatch for element {element.codegen.element_data.element_id}")
        logger.error(f"  Existing blocks: {existing_block_count}")
        logger.error(f"  Generated blocks: {generated_block_count}")
        assert False, f"Block count mismatch for element {element.codegen.element_data.element_id}"
    
    # Validate each block has the same address and values structure
    for i, existing_block in enumerate(element.existing_settings.template_block_settings):
        if i >= len(element.generated_settings.template_block_settings):
            logger.error(f"Error: Missing generated block at index {i} for element {element.codegen.element_data.element_id}")
            assert False, f"Missing generated block at index {i}"
        
        generated_block = element.generated_settings.template_block_settings[i]
        
        # Check block address
        if (existing_block.address.block_type != generated_block.address.block_type or
            existing_block.address.block_index != generated_block.address.block_index or
            existing_block.address.block_id != generated_block.address.block_id):
            logger.error(f"Error: Block address mismatch at index {i} for element {element.codegen.element_data.element_id}")
            logger.error(f"  Existing: {existing_block.address}")
            logger.error(f"  Generated: {generated_block.address}")
            assert False, f"Block address mismatch at index {i}"
        
        # Check values structure
        existing_value_keys = set(existing_block.values.keys())
        generated_value_keys = set(generated_block.values.keys())
        
        if existing_value_keys != generated_value_keys:
            missing_keys = existing_value_keys - generated_value_keys
            extra_keys = generated_value_keys - existing_value_keys
            logger.error(f"Error: Block values mismatch at index {i} for element {element.codegen.element_data.element_id}")
            logger.error(f"  Missing keys: {missing_keys}")
            logger.error(f"  Extra keys: {extra_keys}")
            assert False, f"Block values structure mismatch at index {i}"
    
    # logger.info(f"✅ Structure validation passed for element {element.codegen.element_data.element_id}")


def validate_section_elements_structure(section: SectionTemplateJsonGeneration):
    """
    Validate that all elements in a section have properly structured generated_settings.
    
    Args:
        section: The section containing elements to validate
    """
    logger.info(f"🔍 Validating structure for section: {section.section_name}")
    
    for element in section.elements:
        validate_generated_settings_structure(element)
    
    logger.info(f"✅ Section validation completed for: {section.section_name}")
