"""
Template generation utilities for creating template JSON from sections.
"""

from template_json_builder.models.autopop_dataclasses.section_autopopulation import SectionTemplateJsonGeneration, ElementTemplateJsonGeneration
from template_json_builder.autopopulation.utils.reverse_engineer import reverse_template_generation_to_json, reverse_template_generation_to_expanded_json

def create_template_json(
    section: SectionTemplateJsonGeneration, 
    use_generated: bool = True,
    use_expanded_format: bool = False
) -> dict:
    """
    Create template JSON for a section.
    
    Args:
        section: The section to convert
        use_generated: Whether to use generated_settings (True) or existing_settings (False)
        use_expanded_format: Whether to use expanded format (True) or Shopify format (False)
        
    Returns:
        Template JSON dictionary
    """
    # Create a temporary section with the desired settings
    temp_section = _create_temp_section_with_settings(section, use_generated)
    
    # Use appropriate reverse engineering function based on format
    if use_expanded_format:
        return reverse_template_generation_to_expanded_json(temp_section)
    else:
        return reverse_template_generation_to_json(temp_section)


def _create_temp_section_with_settings(
    section: SectionTemplateJsonGeneration, 
    use_generated: bool
) -> SectionTemplateJsonGeneration:
    """
    Create a temporary section with either existing or generated settings.
    
    Args:
        section: Original section
        use_generated: Whether to use generated or existing settings
        
    Returns:
        Temporary section with modified settings
    """
    # Create a copy of the section
    temp_section = SectionTemplateJsonGeneration(
        section_name=section.section_name,
        section_type=section.section_type,
        id=section.id,
        index=section.index,
        elements=[],
        block_type_to_count_mapping=section.block_type_to_count_mapping.copy(),
        block_order=section.block_order.copy(),
        section_extras_schema=section.section_extras_schema,
        section_extras_template_json=section.section_extras_template_json
    )
    
    # Copy elements with the desired settings
    for element in section.elements:
        temp_element = ElementTemplateJsonGeneration(
            codegen=element.codegen,
            existing_settings=element.existing_settings,
            autopopulation_metadata=element.autopopulation_metadata,
            generated_settings=element.generated_settings
        )
        
        # Choose which settings to use for the output
        if use_generated:
            # Use generated settings for the output
            temp_element.existing_settings = element.generated_settings
        else:
            # Use existing settings for the output
            temp_element.existing_settings = element.existing_settings
        
        temp_section.elements.append(temp_element)
    
    return temp_section
