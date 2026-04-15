from typing import List, Dict
from template_json_builder.lib.google_sheet_utils import read_sheet
from template_json_builder.models.schema_and_code import section_schema_properties
from template_json_builder.models.schema_and_code import element_level_properties
from typing import Dict, Optional
from template_json_builder.lib.utils import csv_utils


_SCHEMA = {
    "section_overview": {
        "screenshot_link" : "STRING",
        "screenshot_image" : "STRING",
        "section_type" : "STRING",
        "section_subtype": "STRING",
        "section_index" : "STRING",
        "section_id" : "STRING",
        "section_liquid_name" : "STRING",
        "section_name" : "STRING",
        "block_size": "STRING",
        "section_reference_url" : "STRING",
    },
    "section_schema_definition": {
        "section_liquid_name": "STRING",
        "element_id": "STRING",
        "element_type": "STRING",
        "block_type": "STRING",
        "html_code_label": "STRING",
        "content_from_product_object": "STRING",
        "css_rule": "STRING",
        "control_field_id": "STRING",
        "control_field_value": "STRING",
        "control_field_label": "STRING",
        "content_fill_phase": "STRING",
        "content_fill_phase_labels": "STRING",
        "background_color_source": "STRING",
        "styling_semantic_name": "STRING"
    }
}


def _parse_schema_sheets(sheet_id):
    sheet_outputs = read_sheet.extract_worksheet_using_schema(sheet_id, _SCHEMA)
    return sheet_outputs['section_overview'], sheet_outputs['section_schema_definition']


def parse_and_valid_schema_sheets(sheet_id):
    section_overview, section_schema_definition =  _parse_schema_sheets(sheet_id = sheet_id)
    validate_section_overview(section_overview)
    return section_overview, section_schema_definition



def validate_section_overview(section_overview_outputs: List[Dict]) -> None:
    """
    Validates the section overview data to ensure required conditions are met.

    Args:
        section_overview_outputs (List[Dict]): The list of section overview rows.

    Raises:
        ValueError: If any validation check fails.
    """
    section_ids = set()
    expected_index = 1

    for row in section_overview_outputs:
        # Check if section_name is not empty
        section_name = row.get("section_name", "").strip()
        if not section_name:
            raise ValueError(f"Validation Error: Section name is missing in row: {row}")

        # Check if section_id is unique
        section_id = row.get("section_id", "").strip()
        if section_id in section_ids:
            raise ValueError(f"Validation Error: Duplicate section_id '{section_id}' found.")
        section_ids.add(section_id)

        # Check if section_index is sequential (1, 2, 3, ...)
        section_index = row.get("section_index", "").strip()
        if not section_index.isdigit() or int(section_index) != expected_index:
            raise ValueError(
                f"Validation Error: Section index '{section_index}' is invalid or out of order. "
                f"Expected index: {expected_index}"
            )
        expected_index += 1


def parse_row_to_control_field_data(row: dict) -> Optional[section_schema_properties.ControlFieldData]:
    """
    Parses a row with `control_field_id` and `control_field_value` into a ControlFieldData dataclass.
    
    Args:
        row (dict): A dictionary containing `control_field_id` and `control_field_value`.

    Returns:
        Optional[ControlFieldData]: Parsed ControlFieldData instance, or None if both fields are empty.

    Raises:
        ValueError: If only one of the fields is empty or if both fields are not non-empty strings.
    """
    control_field_id = row["control_field_id"].strip()
    control_field_value = row["control_field_value"].strip()

    # Check if both fields are empty
    if not control_field_id and not control_field_value:
        return None

    # Ensure both fields are non-empty
    if not control_field_id or not control_field_value:
        raise ValueError(
            f"Invalid row: Both `control_field_id` and `control_field_value` must be non-empty. Row: {row}"
        )

    # Parse and return the dataclass
    return section_schema_properties.ControlFieldData(
        control_field_id=control_field_id,
        control_field_value=control_field_value,
    )


def parse_row_to_section_element(
    row: Dict, 
    element_type_keyed_element_info: Dict[str, element_level_properties.ElementInfo]
) -> section_schema_properties.SectionElementDef:
    """
    Parses a single row into a SectionElementDef object.

    Args:
        row (Dict): A row from the section schema definition.
        element_type_keyed_element_info (Dict[str, ElementInfo]): A mapping from element type (str) to ElementInfo.

    Returns:
        SectionElementDef: The parsed SectionElementDef object.

    Raises:
        ValueError: If the element type is not found in the provided mapping.
    """
    element_type = row["element_type"].strip()
    if not element_type:
        raise ValueError(f"Empty element type found in row: {row}")

    is_control_variable = element_type.startswith('layout_control')
    element_info = None
    if not is_control_variable:
        if element_type not in element_type_keyed_element_info:
            raise ValueError(f"Invalid element type '{element_type}' in row: {row}")

        # Retrieve the element info
        element_info = element_type_keyed_element_info[element_type]

    is_element_inside_block = row["block_type"] != "wwai_base_settings"
    block_type = row["block_type"] if row["block_type"] != "wwai_base_settings" else ""
    should_css_be_defined_inside_block = row["css_rule"] != "section"
    add_content_open_field = row['content_from_product_object'].strip() == ""

    # Parse the element data
    if is_control_variable:
        control_field_label = row["control_field_label"].strip()
        assert control_field_label != "", "control_field_label cannot be blank for a layout control element"
        element_data = section_schema_properties.ControlVariablesData(
            element_id=row["element_id"].strip(),
            element_type=element_type,
            is_element_inside_block=is_element_inside_block,
            block_type=block_type if is_element_inside_block else None,
            control_field_label=control_field_label,
        )
    else:
        element_data = element_level_properties.ElementCodeGenerationData(
            element_id=row["element_id"],
            element_info=element_info.model_dump(),  # Convert ElementInfo to a dictionary
            is_element_inside_block=is_element_inside_block,
            block_type=block_type if is_element_inside_block else None,
            should_css_be_defined_inside_block=should_css_be_defined_inside_block,
            add_content_open_field=add_content_open_field,
            html_code_label=row["html_code_label"],
        )

    # Parse auto-population metadata
    # We have deprectaed creation of autopopulation_metadata here, we are moving it to a 
    # new autopopulation object. Refer section_autopopulation.py for more details.
    # autopopulation_metadata = parse_row_to_template_autopopulation_data(row)
    control_field_data = parse_row_to_control_field_data(row)

    # Return the SectionElementDef object.
    return section_schema_properties.SectionElementDef(
        is_control_variable=is_control_variable,
        element_data=element_data.model_dump(),
        control_field_data=control_field_data.model_dump() if control_field_data  else None,
    )


def parse_string_to_dict(input_string: str) -> dict[str, int]:
    """
    Parses a string into a dictionary of str to int by splitting on commas and colons.

    Args:
        input_string (str): The input string to parse (e.g., "content: 10, image_text: 5").

    Returns:
        dict[str, int]: A dictionary with keys as strings and values as integers.
    """
    if input_string.strip() == "":
        return  {}
    
    result = {}
    pairs = input_string.split(",")  # Split on commas
    for pair in pairs:
        key, value = pair.split(":")  # Split each pair on colon
        result[key.strip()] = int(value.strip())  # Strip spaces and convert value to int
    return result