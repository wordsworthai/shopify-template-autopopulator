from template_json_builder.models.schema_and_code import element_level_properties
from template_json_builder.code_generator.schema_generator import section_schema_generation


def generate_schema_for_section(
    section_level_section_settings_schema: list,
    section_level_block_type_to_block_settings_schema: dict,
    section_name: str
) -> element_level_properties.SchemaGenerationResult:
    """
    Generates a schema for a section and returns the result.

    Args:
        section_liquid_filename (str): The liquid filename of the section.
        section_level_section_settings_schema (list): Section-level schema settings.
        section_level_block_type_to_block_settings_schema (dict): Block type to block schema settings.
        section_name (str): The name of the section.

    Returns:
        SchemaGenerationResult: The generated schema result.
    """
    # Generate the Shopify schema and schema string
    shopify_schema, schema_string = section_schema_generation.generate_complete_shopify_schema(
        section_level_section_settings_schema,
        section_level_block_type_to_block_settings_schema,
        section_name=section_name
    )

    # Return the schema result
    return element_level_properties.SchemaGenerationResult(
        section_settings=section_level_section_settings_schema,
        block_type_to_block_section_settings=section_level_block_type_to_block_settings_schema,
        shopify_schema=shopify_schema,
        schema_string=schema_string
    )


def merge_settings(
    section_settings, block_type_to_block_section_settings,
    new_section_settings, new_block_type_to_block_settings
):
    """
    Merges new section settings and block type-to-block settings into existing ones.

    Parameters:
        section_settings (list): The existing section settings to be updated.
        block_type_to_block_section_settings (dict): The existing block type-to-block settings dictionary.
        new_section_settings (list): The new section settings to be merged.
        new_block_type_to_block_settings (dict): The new block type-to-block settings to be merged.

    Returns:
        None: The function updates the `section_settings` list and `block_type_to_block_section_settings` dictionary in place.
    """
    # Extend section settings
    section_settings.extend(new_section_settings)

    # Merge block type-to-block settings
    for block_type, block_settings in new_block_type_to_block_settings.items():
        if block_type not in block_type_to_block_section_settings:
            block_type_to_block_section_settings[block_type] = []
        block_type_to_block_section_settings[block_type].extend(block_settings)