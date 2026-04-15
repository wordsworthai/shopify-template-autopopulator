from typing import List, Dict
from template_json_builder.code_generator.code_generator import control_element_builder
from template_json_builder.code_generator.code_generator import core_non_control_element_builder
from template_json_builder.code_generator.schema_generator import section_schema_utils
from template_json_builder.models.schema_and_code import SectionOutputData
from template_json_builder.code_generator.code_generator import merge_element_code
from template_json_builder.code_generator.code_generator import default_element_code
from template_json_builder.code_generator.code_generator import custom_shopify_field_utils

def build_section_from_section_details(
        section_liquid_filename: str, 
        sections_detail, 
        bypass_element_code_creation = False,
        custom_fields: List[Dict] = None,
        brand_metadata = {},
        asset_mapper=None
    ) -> SectionOutputData:
    """
    Processes a section's details and generates all required outputs for the section.

    Args:
        section_liquid_filename (str): The liquid filename for the section.
        sections_detail: The details of the section, including its elements.

    Returns:
        SectionOutputData: A dataclass containing all generated outputs for the section.
    """
    section_element_def_and_creation_result = []
    section_level_css_code_list = []
    section_level_custom_css_code_list = []
    section_level_section_settings_schema = []
    section_level_block_type_to_block_settings_schema = {}


    # 1) Pre-validate & group custom fields (tuple keys)
    custom_fields = custom_fields or []
    custom_fields_schema = custom_shopify_field_utils.validate_and_group(custom_fields)
    by_element = custom_fields_schema["by_element"]                       # dict[(elem_id, block_type)] -> {section, blocks}
    without_element = custom_fields_schema["without_element"]             # { section: [...], blocks_by_type: {...} }

    # Build a set of valid keys (elem_id, block_type) for this section
    valid_keys: set[tuple[str, str]] = set()
    for element in sections_detail.elements:
        elem_id = element.element_data.element_id
        block_type = element.element_data.block_type or "wwai_base_settings"   # "" denotes section scope key
        valid_keys.add((elem_id, block_type))

    # Ensure all by_element keys are valid (fast, actionable error)
    for key in by_element.keys():
        if key not in valid_keys:
            eid, btype = key
            raise ValueError(f"Custom field references unknown element key: (element_id='{eid}', block_type='{btype or 'section'}')")

    # 2) Process each element (attach element-scoped custom fields before global merge)
    for element in sections_detail.elements:
        element_output = None

        if element.is_control_variable:
            # Process control variables
            element_output = control_element_builder.build_control_variable(element.element_data)
        else:
            # Process non-control elements
            element_output = core_non_control_element_builder.build_core_non_control_element(
                element.element_data,
                class_prefix=".section-{{ section.id }}",
                bypass_element_code_creation = bypass_element_code_creation,
                brand_metadata = brand_metadata,
                asset_mapper = asset_mapper
            )
            # Add CSS for non-control elements
            section_level_css_code_list.append(element_output.css_strings_output)
            section_level_custom_css_code_list.append(element_output.custom_css_string)
        
        # Ensure the element_output is not None
        assert element_output is not None, "element_output is none"

        # Append the element definition and its output to the tracking list
        section_element_def_and_creation_result.append((element, element_output))


        block_type_for_custom_field_lookup = element.element_data.block_type or "wwai_base_settings"
        bucket = by_element.get((element.element_data.element_id, block_type_for_custom_field_lookup))
        if bucket:
            # Section-scope custom settings targeting this element
            if bucket["section"]:
                # element_output.section_settings_schema is a list[dict]
                element_output.section_settings_schema = list(element_output.section_settings_schema) + bucket["section"]

            if bucket["blocks"]:
                assert block_type_for_custom_field_lookup != "wwai_base_settings", "Block type for custom field lookup should not be section scope"
                existing = element_output.block_type_to_block_settings_schema.get(block_type_for_custom_field_lookup, [])
                element_output.block_type_to_block_settings_schema[block_type_for_custom_field_lookup] = list(existing) + bucket["blocks"]

        # Merge settings for the schema
        section_schema_utils.merge_settings(
            section_level_section_settings_schema,
            section_level_block_type_to_block_settings_schema,
            element_output.section_settings_schema,
            element_output.block_type_to_block_settings_schema
        )

    # 3) Merge unattached custom fields at the very end
    # 3a) Section-scope unattached
    if without_element["section"]:
        section_schema_utils.merge_settings(
            section_level_section_settings_schema,
            section_level_block_type_to_block_settings_schema,
            without_element["section"],
            {},  # no blocks in this call
        )

    # 3b) Block-scope unattached (grouped by block type)
    for btype, settings in without_element["blocks_by_type"].items():
        # Put them in the block_type accumulator directly
        existing = section_level_block_type_to_block_settings_schema.get(btype, [])
        section_level_block_type_to_block_settings_schema[btype] = list(existing) + settings


    # Generate the final schema for the section
    section_schema = section_schema_utils.generate_schema_for_section(
        section_level_section_settings_schema=section_level_section_settings_schema,
        section_level_block_type_to_block_settings_schema=section_level_block_type_to_block_settings_schema,
        section_name=sections_detail.section_name
    )
    
    # TODO: Build a util to package html code for different elements in a nice way.
    if not bypass_element_code_creation:
        html_code = merge_element_code.build_merged_section_liquid_code(section_element_def_and_creation_result)
    else:
        html_code = default_element_code.get_default_element_liquid_code()

    section_elements=[
        (element.model_dump(), element_output.model_dump())
        for (element, element_output) in section_element_def_and_creation_result
    ]

    # Return the SectionOutputData object
    return SectionOutputData(
        section_liquid_filename=section_liquid_filename,
        section_name=sections_detail.section_name,
        section_schema=section_schema,
        css_definitions="\n".join(section_level_css_code_list),
        custom_css_definitions="\n\n".join(section_level_custom_css_code_list),
        html_code=html_code.model_dump(),
        section_elements=section_elements
    )