from template_json_builder.autopopulation.autopopulators.element_level_populators.utils import element_property_schema_generation_utils
from template_json_builder.models.schema_and_code.section_schema_properties import SectionData
from typing import Dict, Any
from motor.motor_asyncio import AsyncIOMotorDatabase
import logging
logger = logging.getLogger(__name__)

async def read_editor_visibility_collection(
    db: AsyncIOMotorDatabase,
    collection_name: str,
) -> Dict[str, Any]:
    """
    Read the entire section_element_field_visibility collection and return all documents as a list.
    
    Args:
        db: Database instance (Motor async)
        collection_name: Collection name (e.g., "section_element_field_visibility")
    
    Returns:
        Dictionary with:
        - "success": bool indicating if operation succeeded
        - "data": list of dictionaries representing all documents in the collection
        - "count": int number of documents retrieved
        - "error": optional error message if operation failed
    """
    try:
        # Create MongoDB client
        collection = db[collection_name]
        
        # Check if collection exists (Motor async)
        collection_names = await db.list_collection_names()
        if collection_name not in collection_names:
            return {
                "success": True,
                "data": [],
                "count": 0,
            }
        
        # Read all documents (Motor async)
        cursor = collection.find({})
        documents = await cursor.to_list(length=None)  # Get all documents
        
        # Convert ObjectId to string for JSON serialization
        for doc in documents:
            if "_id" in doc and hasattr(doc["_id"], "__str__"):
                doc["_id"] = str(doc["_id"])
        
        return {
            "success": True,
            "data": documents,
            "count": len(documents),
        }
    except Exception as e:
        return {
            "success": False,
            "data": [],
            "count": 0,
            "error": str(e),
        }


async def fetch_editor_visibility_collection(
    db: AsyncIOMotorDatabase,
    collection_name: str,
) -> Dict[str, Any]:
    """
    Fetch the section_element_field_visibility collection and return all documents as a list.
    
    Raises:
        RuntimeError: If the database operation fails
        ValueError: If the response format is invalid
    """
    response = await read_editor_visibility_collection(
        db=db,
        collection_name=collection_name,
    )

    # Check if response has the expected structure
    if not isinstance(response, dict):
        raise ValueError(f"Expected dict response, got {type(response)}")
    
    if 'success' not in response:
        raise ValueError("Response missing 'success' key")
    
    if not response['success']:
        error_msg = response.get('error', 'Unknown error')
        raise RuntimeError(
            f"Failed to fetch editor visibility collection '{collection_name}': {error_msg}"
        )
    
    if 'data' not in response:
        raise ValueError("Response missing 'data' key")
    
    data = response['data']
    
    if not isinstance(data, list):
        raise ValueError(f"Expected list data, got {type(data)}")

    element_to_property_names_to_visible = {}
    for row in data:
        if not isinstance(row, dict):
            continue  # Skip invalid rows
        if 'element_type' not in row or 'property_field_name' not in row or 'is_editor_visible' not in row:
            continue  # Skip rows missing required fields
        
        if row['element_type'] not in element_to_property_names_to_visible:
            element_to_property_names_to_visible[row['element_type']] = {}
        
        element_to_property_names_to_visible[row['element_type']][row['property_field_name']] = row['is_editor_visible']
    return element_to_property_names_to_visible


def create_section_properties_visibility_map(
    raw_config, 
    element_to_property_names_to_visible: Dict[str, Dict[str, bool]]
):
    parsed_config = SectionData.model_validate(raw_config)
    section_properties_visibility_map = {}
    for element in parsed_config.elements:
        if element.is_control_variable:
            continue

        for element_property_info in element.element_data.element_info.properties:
            device_list = element_property_schema_generation_utils.get_device_list(
                element_property_info.styles_info.differ_across_devices
            )

            for device in device_list:
                open_field_name = element_property_schema_generation_utils.generate_open_field_id_for_element_property_for_device(
                    element.element_data.element_id,
                    element_property_info,
                    device=device
                )
                property_field_name = element_property_info.property_field_name
                add_content_open_field = element.element_data.add_content_open_field
                should_skip = element_property_schema_generation_utils.should_skip_property(
                    element.element_data.element_info.element_type,
                    property_field_name,
                    add_content_open_field
                )
                if should_skip:
                    logger.info(f"skipping property: {property_field_name}")
                    continue

                assert element.element_data.element_info.element_type in element_to_property_names_to_visible
                element_type_properties_visible_map = element_to_property_names_to_visible[element.element_data.element_info.element_type]

                assert property_field_name in element_type_properties_visible_map
                lookup_key = None
                if element.element_data.is_element_inside_block:
                    if element_property_info.shopify_schema_info.varies_across_blocks:
                        lookup_key = open_field_name + "||" + element.element_data.block_type
                    else:
                        lookup_key = open_field_name + "||" + "wwai_base_settings"
                else:
                    lookup_key = open_field_name + "||" + "wwai_base_settings"
                
                section_properties_visibility_map[lookup_key] = {
                    'element_id': element.element_data.element_id,
                    'block_type': element.element_data.block_type,
                    'property_field_name': property_field_name,
                    'varies_across_blocks': element_property_info.shopify_schema_info.varies_across_blocks,
                    'device': device,
                    'is_visible': element_type_properties_visible_map[property_field_name],
                }
    return section_properties_visibility_map

