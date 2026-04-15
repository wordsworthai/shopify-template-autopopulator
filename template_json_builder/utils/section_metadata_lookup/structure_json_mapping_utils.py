"""
Structure JSON mapping utilities for extracting semantic field mappings from database.
"""
from typing import Dict, Any, Optional, Union
from pymongo.database import Database
from motor.motor_asyncio import AsyncIOMotorDatabase
import logging

from template_json_builder.utils.section_metadata_lookup.db_utils import fetch_from_collection

logger = logging.getLogger(__name__)

STYLES_DB = "styles"
STRUCTURE_JSON_COLLECTION = "structure_json"
# Database and collection constants
STRUCTURE_JSON_SEMANTIC_MAP_LOOKUP_NAME = "autopop_semantic_name_2025-02-07"


def extract_structure_json_mapping(structure_json: Dict[str, Any]) -> Dict[str, Dict[str, str]]:
    """
    Extract a mapping from structure JSON data.
    
    Args:
        structure_json: The structure_json field from the database result
        
    Returns:
        Dict mapping: type => name => description
        Example: {
            "text": {
                "main_heading": "Typically the hero banner heading",
                "section_heading": "Typically the section headings, or text you want to highlight in every"
            },
            "font_color": {
                "dominant_color_1": "used across most of the body"
            }
        }
    """
    try:
        mapping = {}
        
        # Get the Fields object from structure_json
        fields = structure_json.get('Fields', {})
        
        if not isinstance(fields, dict):
            logger.warning("Structure JSON 'Fields' is not a dictionary")
            return mapping
        
        # Iterate through each field type (text, button, font_color, etc.)
        for field_type, field_array in fields.items():
            if isinstance(field_array, list):
                mapping[field_type] = {}
                
                # Iterate through each field in the array
                for field_obj in field_array:
                    if isinstance(field_obj, dict):
                        name = field_obj.get('Name', '').rstrip(',')  # Remove trailing comma
                        description = field_obj.get('Description', '').rstrip(',')  # Remove trailing comma
                        
                        if name and description:
                            mapping[field_type][name] = description
        
        logger.info(f"Extracted structure mapping with {len(mapping)} field types")
        return mapping
        
    except Exception as e:
        logger.error(f"Error extracting structure JSON mapping: {str(e)}")
        return {}


async def get_structure_json_mapping(
    mongo_uri: Optional[str] = None,
    db: Optional[Union[Database, AsyncIOMotorDatabase]] = None
) -> Dict[str, Any]:
    """
    Get the structure JSON mapping from the database.
    
    Args:
        mongo_uri: MongoDB connection URI (required if db is not provided)
        db: MongoDB database instance (optional, will use mongo_uri if not provided)
    
    Returns:
        Dict with success status and the extracted mapping:
        {
            "success": bool,
            "mapping": Dict[str, Dict[str, str]],  # type => name => description
            "field_types": List[str],  # List of field types found
            "total_fields": int,  # Total number of fields across all types
            "error": Optional[str]  # Error message if success is False
        }
    """
    try:
        # Fetch structure JSON from database
        structure_result = await fetch_from_collection(
            collection_name=STRUCTURE_JSON_COLLECTION,
            query={
                "name": STRUCTURE_JSON_SEMANTIC_MAP_LOOKUP_NAME
            },
            db_name=STYLES_DB,
            mongo_uri=mongo_uri,
            db=db
        )
        
        if not structure_result.status or not structure_result.data:
            logger.warning("Structure JSON not found")
            return {
                "success": False,
                "error": "Structure JSON not found",
                "mapping": {},
                "field_types": [],
                "total_fields": 0
            }
        
        # Extract the structure_json field from the first result
        structure_json = structure_result.data[0].get('structure_json', {})
        
        if not structure_json:
            logger.warning("Structure JSON document found but 'structure_json' field is empty")
            return {
                "success": False,
                "error": "Structure JSON field is empty",
                "mapping": {},
                "field_types": [],
                "total_fields": 0
            }
        
        # Extract the mapping
        mapping = extract_structure_json_mapping(structure_json)
        
        return {
            "success": True,
            "mapping": mapping,
            "field_types": list(mapping.keys()),
            "total_fields": sum(len(fields) for fields in mapping.values())
        }
        
    except Exception as e:
        logger.error(f"Error getting structure JSON mapping: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "mapping": {},
            "field_types": [],
            "total_fields": 0
        }
