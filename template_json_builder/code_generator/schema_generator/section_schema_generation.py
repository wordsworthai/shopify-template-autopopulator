import json
from template_json_builder.code_generator.schema_generator import element_schema_generation
from template_json_builder.models.schema_and_code import element_level_properties

def generate_complete_shopify_schema(
    section_settings, 
    block_type_to_block_section_settings, 
    section_name
):
    """
    Generates a complete Shopify schema and a formatted string for use in Liquid files.

    Args:
        section_settings (list): List of settings for the section level.
        block_type_to_block_section_settings (dict): Mapping of block types to their settings.
        section_name (str): The name of the section.

    Returns:
        tuple: A tuple containing:
            - dict: The complete Shopify schema as a dictionary.
            - str: A formatted string with {% schema %} and {% endschema %} for Liquid files.
    """
    presets = [
        {
            "name": section_name
        }
    ]

    # Generate the section schema dictionary
    section_entry = {
        "name": section_name,
        "settings": section_settings,
        "blocks": [],
        "presets": presets
    }

    # Add block settings to the section
    for block_type, block_settings in block_type_to_block_section_settings.items():
        block_entry = {
            "type": block_type,
            "name": block_type.replace("_", " ").title(),  # Human-readable name
            "settings": block_settings
        }
        section_entry["blocks"].append(block_entry)

    # Generate the formatted string for Shopify Liquid files
    schema_string = (
        "{% schema %}\n"
        f"{json.dumps(section_entry, indent=4)}\n"
        "{% endschema %}"
    )

    return section_entry, schema_string


def generate_schema_from_element_code_generation_configs(
    element_code_generation_config_list, 
    section_name
) -> element_level_properties.SchemaGenerationResult:
    """
    Processes a list of element code generation configs to generate Shopify schema and schema string.

    Args:
        element_code_generation_config_list (list): List of element code generation configs.
        section_name (str): Name of the section for the Shopify schema.

    Returns:
        SchemaGenerationResult: A Pydantic model containing section settings, block type mappings, Shopify schema, and schema string.
    """
    section_settings = []
    block_type_to_block_section_settings = {}

    for element_code_generation_config in element_code_generation_config_list:
        section_settings_schema, block_type_to_block_settings_schema = element_schema_generation.generate_element_level_schema(
            element_code_generation_config
        )
        section_settings.extend(section_settings_schema)
        for block_type, block_settings in block_type_to_block_settings_schema.items():
            if block_type not in block_type_to_block_section_settings:
                block_type_to_block_section_settings[block_type] = []
            block_type_to_block_section_settings[block_type].extend(block_settings)

    shopify_schema, schema_string = generate_complete_shopify_schema(
        section_settings, 
        block_type_to_block_section_settings, 
        section_name=section_name
    )

    return element_level_properties.SchemaGenerationResult(
        section_settings=section_settings,
        block_type_to_block_section_settings=block_type_to_block_section_settings,
        shopify_schema=shopify_schema,
        schema_string=schema_string
    )
