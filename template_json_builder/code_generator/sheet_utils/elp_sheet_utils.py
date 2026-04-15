from template_json_builder.lib.google_sheet_utils import read_sheet
from typing import List, Any, Dict
from template_json_builder.models.schema_and_code import element_level_properties
import re
from typing import Union, Dict, List, Optional
from template_json_builder.lib.utils import csv_utils
import json


ELEMENT_LEVEL_PROPERTIES_SCHEMA = {
    "key": "STRING",
    "group_name": "STRING",
    "group_position": "NUMBER",
    "element_type": "ENUM||text,link,image,container,outer_container,button,product,icon,video,star,tag_container,simple_video_autoplay_mute,input,checkbox,dropdown,html,form",
    "element_category": "ENUM||CORE,HIGHER_ORDER_ELEMENT",
    "property_field_name": "STRING",
    "property_styling_sub_fields": "STRING",
    "property_field_type": "ENUM||CONTENT,CSS_PROPERTY,CSS_PROPERTY_HOVER,HTML_ATTRIBUTE,LAYOUT_PROPERTY,NA,SHOPIFY_ATTRIBUTE,LAYOUT_CONTROL_PROPERTY,-",
    "property_field_subtype": "STRING",
    "property_value_unit": "ENUM||-,px,deg,%,em",
    "property_value_helper": "STRING",
    "shopify_schema_field_type": "ENUM||-,richtext,color,select,range,checkbox,url,text,color_background,product,number,image_picker,video,html",
    "shopify_schema_field_metadata": "STRING",
    "default": "STRING",
    "default_value": "STRING",
    "must_have": "BOOL||1:yes,0:no",
    "differ_across_devices": "BOOL||1:yes,0:no",
    "varies_across_blocks": "BOOL||1:yes,0:no",
    "notes": "STRING",
    "module": "ENUM||content,container_color,element_button_color,element_text_color,element_misc_color,element_link_color,styling_module,layout_control,layout_font_size,ada,journey,performance,element_input_color"
}



def extract_and_process_sheets(spreadsheet_id, worksheet_name):
    """
    Extracts and processes data from multiple worksheets in a Google Sheets document.

    Args:
    - spreadsheet_id (str): The ID of the Google Sheets document.
    - worksheet_names (list of str): List of worksheet names to be processed.

    Returns:
    - list of dict: A list of dictionaries containing data from all specified worksheets with an added 'worksheet_name' field.
    """
    worksheet_schema = dict(ELEMENT_LEVEL_PROPERTIES_SCHEMA)        
    sheet_outputs = read_sheet.extract_worksheet_using_schema(spreadsheet_id, {worksheet_name: worksheet_schema})
    assert len(sheet_outputs) == 1
    return sheet_outputs[worksheet_name]



def enforce_consistent_value(dicts: List[Dict[str, Any]], key: str) -> Any:
    """
    Ensures that all dictionaries in the list have the same value for the given key.
    
    Args:
        dicts (List[Dict[str, Any]]): List of dictionaries to check.
        key (str): The key whose value should be consistent across all dictionaries.

    Returns:
        Any: The consistent value for the given key.

    Raises:
        ValueError: If the values for the given key are not consistent across dictionaries.
        KeyError: If the key is missing in any dictionary.
    """
    if not dicts:
        raise ValueError("The list of dictionaries is empty.")

    # Get the value for the first dictionary
    first_value = dicts[0].get(key, None)
    
    # Check consistency across the rest of the dictionaries
    for i, d in enumerate(dicts):
        if key not in d:
            raise KeyError(f"The key '{key}' is missing in dictionary at index {i}.")
        if d[key] != first_value:
            raise ValueError(f"Inconsistent value for key '{key}' found at index {i}: {d[key]} (expected: {first_value}).")
    
    return first_value


def parse_shopify_metadata(
    shopify_schema_field_type: str, 
    shopify_schema_field_metadata: str
) -> Optional[Union[Dict[str, float], List[str]]]:
    """
    Parses Shopify schema field metadata into the appropriate format.

    Args:
        shopify_schema_field_type (str): The type of the Shopify schema field (e.g., 'range', 'select').
        shopify_schema_field_metadata (str): The metadata string to parse.

    Returns:
        Union[Dict[str, float], List[str]]: Parsed metadata as a dictionary (for range) or list (for select).
    
    Raises:
        ValueError: If the metadata format is invalid for the given field type.
    """
    shopify_schema_field_type = shopify_schema_field_type.lower()
    
    if shopify_schema_field_type == "range":
        # Match a range string like "Min: -1, Max: 50, Step: 1"
        range_pattern = r"Min:\s*(-?\d+(\.\d+)?),\s*Max:\s*(-?\d+(\.\d+)?),\s*Step:\s*(-?\d+(\.\d+)?)"
        match = re.match(range_pattern, shopify_schema_field_metadata)
        if not match:
            raise ValueError(f"Invalid range metadata format: {shopify_schema_field_metadata}")
        return {
            "min": float(match.group(1)),
            "max": float(match.group(3)),
            "step": float(match.group(5)),
        }
    
    elif shopify_schema_field_type == "select":
        # Match an options string like "Options: none, left, center, right, justify"
        if not shopify_schema_field_metadata.startswith("Options:"):
            raise ValueError(f"Invalid select metadata format: {shopify_schema_field_metadata}")
        options = (shopify_schema_field_metadata[len("Options:"):]).strip().split(",")
        return [option.strip() for option in options]
    
    else:
        assert shopify_schema_field_metadata == "-"
        return None


def parse_element_info(element_type: str, element_properties_list: List[Dict[str, Any]]) -> element_level_properties.ElementInfo:
    """
    Parses a list of property rows for a given element type into an ElementInfo object.

    Args:
        element_type (str): The type of the element (e.g., 'text', 'button').
        element_properties_list (List[Dict[str, Any]]): List of property rows for the element.

    Returns:
        ElementInfo: Parsed ElementInfo object.
    """
    # Extract element category (consistent across properties)
    element_category = enforce_consistent_value(element_properties_list, key="element_category")
    element_category_enum = element_level_properties.ElementCategory(element_category)

    # Parse each property into ElementPropertyInfo
    properties = []
    for property_row in element_properties_list:
        # Parse nested fields with handling for "-" and empty values
        property_styling_sub_fields = (
            property_row.get("property_styling_sub_fields", "")
            .split(",") if property_row.get("property_styling_sub_fields", "") not in ["", "-"] else []
        )

        autopopulation_info = element_level_properties.ElementPropertyAutopopulationInfo(
            property_styling_sub_fields=property_styling_sub_fields if property_styling_sub_fields else None,
            module=property_row.get("module", None) if property_row.get("module") != "-" else None,
            default_value=property_row.get("default_value", None) if property_row.get("default_value") != "-" else None,
            property_value_helper=property_row.get("property_value_helper", None) if property_row.get("property_value_helper") != "-" else None,
        )

        styles_info = element_level_properties.ElementPropertyStylesInfo(
            property_field_type=element_level_properties.PropertyFieldType(property_row["property_field_type"]),
            property_field_subtype = element_level_properties.PropertyFieldSubType(property_row["property_field_subtype"]),
            property_value_unit=property_row.get("property_value_unit", None) if property_row.get("property_value_unit") != "-" else None,
            must_have=property_row["must_have"],
            differ_across_devices=property_row["differ_across_devices"]
        )

        shopify_schema_info = element_level_properties.ElementPropertyShopifySchemaInfo(
            shopify_schema_field_type=property_row["shopify_schema_field_type"],
            shopify_schema_field_metadata=parse_shopify_metadata(property_row["shopify_schema_field_type"], property_row.get("shopify_schema_field_metadata", None)),
            default=property_row.get("default", None) if property_row.get("default") != "-" else None,
            varies_across_blocks=property_row["varies_across_blocks"]
        )

        # Create ElementPropertyInfo
        property_info = element_level_properties.ElementPropertyInfo(
            property_field_name=property_row["property_field_name"],
            group_name=property_row["group_name"].strip(),
            group_position=int(property_row["group_position"]),
            autopopulation_info=autopopulation_info,
            styles_info=styles_info,
            shopify_schema_info=shopify_schema_info
        )
        properties.append(property_info)

    # Create and return ElementInfo
    return element_level_properties.ElementInfo(
        element_type=element_level_properties.ElementType(element_type),
        element_category=element_category_enum,
        properties=properties
    )


def group_and_parse_element_info(element_level_properties_worksheet):
    """
    Groups element properties by element type and parses them into ElementInfo objects.

    Args:
        element_level_properties_worksheet (list): List of dictionaries representing the element properties worksheet.

    Returns:
        dict: A dictionary where keys are element types and values are parsed ElementInfo objects.
    """
    # Group properties by element type
    element_type_grouped_property_field_names = csv_utils.group_dict_list_on_key(
        element_level_properties_worksheet,
        keyfn=lambda item: item["element_type"]
    )

    # Parse grouped properties into ElementInfo objects
    element_type_keyed_element_info = {}
    for element_type, element_properties_list in element_type_grouped_property_field_names.items():
        element_info = parse_element_info(element_type, element_properties_list)
        element_type_keyed_element_info[element_type] = element_info

    return element_type_keyed_element_info
