"""
Brand palette lookup utilities for fetching brand style packs from MongoDB.
"""
from typing import Dict, Any, Optional, Union
from pymongo.database import Database
from motor.motor_asyncio import AsyncIOMotorDatabase
import logging

from template_json_builder.models.autopop_dataclasses.prompt_spec.brand_palette import BrandStylePack
from template_json_builder.utils.section_metadata_lookup.db_utils import fetch_from_collection

logger = logging.getLogger(__name__)

BRANDS_DB = "styles"
BRANDS_COLLECTION = "style_pack"


async def get_brand_by_url(
    brand_url: str,
    mongo_uri: Optional[str] = None,
    db: Optional[Union[Database, AsyncIOMotorDatabase]] = None
) -> Optional[Dict[str, Any]]:
    """
    Lookup a brand by its URL.
    
    Args:
        brand_url: The brand URL to search for
        mongo_uri: MongoDB connection URI (required if db is not provided)
        db: MongoDB database instance (optional, will use mongo_uri if not provided)
        
    Returns:
        Brand data dictionary or None if not found
    """
    try:
        query = {"brand_url": brand_url}
        result = await fetch_from_collection(
            collection_name=BRANDS_COLLECTION,
            query=query,
            db_name=BRANDS_DB,
            mongo_uri=mongo_uri,
            db=db
        )
        
        if result.status and result.data:
            brand_data = result.data[0].copy()
            if '_id' in brand_data:
                brand_data['_id'] = str(brand_data['_id'])
            return brand_data
        return None
        
    except Exception as e:
        logger.error(f"Error looking up brand by URL {brand_url}: {str(e)}")
        return None


async def get_brand_palette_data(
    brand_url: str,
    mongo_uri: Optional[str] = None,
    db: Optional[Union[Database, AsyncIOMotorDatabase]] = None
) -> Optional[BrandStylePack]:
    """
    Get the brand style pack for a brand by its URL.
    
    Args:
        brand_url: The brand URL to search for
        mongo_uri: MongoDB connection URI (required if db is not provided)
        db: MongoDB database instance (optional, will use mongo_uri if not provided)
        
    Returns:
        BrandStylePack instance or None if brand not found
        
    Raises:
        ValueError: If brand is found but style_pack data is missing or invalid
    """
    response = await get_brand_by_url(brand_url, mongo_uri=mongo_uri, db=db)
    
    if response is None:
        return None
    
    if 'style_pack' not in response:
        raise ValueError(f"Brand '{brand_url}' found but missing 'style_pack' field")
    
    try:
        brand_stylepack = BrandStylePack(**response['style_pack'])
        brand_stylepack.brand_url = brand_url
        return brand_stylepack
    except Exception as e:
        raise ValueError(f"Invalid style_pack data for brand '{brand_url}': {str(e)}")
