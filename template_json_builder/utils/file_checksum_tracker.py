"""
File checksum tracker for optimizing S3 uploads.
Tracks file checksums in MongoDB to avoid redundant uploads.
Adapted from bundle_pipeline_pkg.shopify_template_compilation.template_compilation.file_checksum_tracker
"""
import hashlib
from datetime import datetime
from typing import Optional, Dict, Union, Tuple
from pymongo.database import Database
from motor.motor_asyncio import AsyncIOMotorDatabase

from template_json_builder.db.queries import S3_ASSET_CHECKSUMS_COLLECTION


def compute_file_checksum(content: str) -> str:
    """
    Compute MD5 checksum of file content.
    
    Args:
        content: File content as string
        
    Returns:
        MD5 checksum as hex string
    """
    return hashlib.md5(content.encode('utf-8')).hexdigest()


async def get_file_checksum_from_db(
    db: Union[Database, AsyncIOMotorDatabase],
    filename: str,
    s3_dir: str
) -> Optional[Dict]:
    """
    Get stored checksum for a file from MongoDB.
    
    Args:
        db: MongoDB database instance
        filename: Name of the file
        s3_dir: S3 directory where file is stored
        
    Returns:
        Document with checksum info or None if not found
    """
    collection = db[S3_ASSET_CHECKSUMS_COLLECTION]
    query = {
        "filename": filename,
        "s3_dir": s3_dir
    }
    
    # Check if it's async or sync database
    if isinstance(db, AsyncIOMotorDatabase):
        return await collection.find_one(query)
    else:
        return collection.find_one(query)


async def should_upload_file(
    db: Union[Database, AsyncIOMotorDatabase],
    filename: str,
    content: str,
    s3_dir: str
) -> Tuple[bool, str]:
    """
    Check if file should be uploaded based on checksum comparison.
    
    Args:
        db: MongoDB database instance
        filename: Name of the file
        content: Current file content
        s3_dir: S3 directory where file will be stored
        
    Returns:
        Tuple of (should_upload: bool, checksum: str)
    """
    current_checksum = compute_file_checksum(content)
    stored_doc = await get_file_checksum_from_db(db, filename, s3_dir)
    
    if stored_doc is None:
        # File never uploaded before
        return True, current_checksum
    
    stored_checksum = stored_doc.get("checksum")
    if stored_checksum != current_checksum:
        # Content has changed
        return True, current_checksum
    
    # Content unchanged
    return False, current_checksum


async def update_file_checksum(
    db: Union[Database, AsyncIOMotorDatabase],
    filename: str,
    checksum: str,
    s3_dir: str,
    s3_url: str
) -> None:
    """
    Update or insert file checksum in MongoDB.
    
    Args:
        db: MongoDB database instance
        filename: Name of the file
        checksum: MD5 checksum of the file
        s3_dir: S3 directory where file is stored
        s3_url: S3 URL of the uploaded file
    """
    collection = db[S3_ASSET_CHECKSUMS_COLLECTION]
    query = {
        "filename": filename,
        "s3_dir": s3_dir
    }
    update = {
        "$set": {
            "checksum": checksum,
            "s3_url": s3_url,
            "last_uploaded": datetime.now()
        },
        "$setOnInsert": {
            "created_at": datetime.now()
        }
    }
    
    # Check if it's async or sync database
    if isinstance(db, AsyncIOMotorDatabase):
        await collection.update_one(query, update, upsert=True)
    else:
        collection.update_one(query, update, upsert=True)


async def get_cached_s3_url(
    db: Union[Database, AsyncIOMotorDatabase],
    filename: str,
    s3_dir: str
) -> Optional[str]:
    """
    Get cached S3 URL for a file if checksum matches.
    
    Args:
        db: MongoDB database instance
        filename: Name of the file
        s3_dir: S3 directory where file is stored
        
    Returns:
        S3 URL if file exists in cache, None otherwise
    """
    doc = await get_file_checksum_from_db(db, filename, s3_dir)
    if doc:
        return doc.get("s3_url")
    return None

