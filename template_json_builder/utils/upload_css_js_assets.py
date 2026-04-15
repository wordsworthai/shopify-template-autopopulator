"""
CSS and JS asset upload utilities.
Adapted from bundle_pipeline_pkg.shopify_template_compilation.template_compilation.upload_css_js_assets
"""
import logging
import tempfile
import os
from typing import Dict, Optional
from pymongo.database import Database

from template_json_builder.config.defaults import DEFAULT_S3_BUCKET_NAME, DEFAULT_S3_REGION
from template_json_builder.models.status_or import StatusOr

logger = logging.getLogger(__name__)
from template_json_builder.models.schema_and_code.shopify_section import Section
from template_json_builder.utils.s3_upload import get_s3_client, upload_file_to_s3, generate_s3_url
from template_json_builder.utils.file_checksum_tracker import (
    should_upload_file,
    get_cached_s3_url,
    update_file_checksum
)


def collect_unique_files_across_sections(
    sections: Dict[str, Section]
) -> Dict[str, Dict[str, str]]:
    """
    Collect and deduplicate CSS and JS files across multiple sections.
    
    Args:
        sections: Dictionary of section_id -> Section objects
        
    Returns:
        Dictionary mapping filename -> {"content": file_content, "type": "css"|"js"}
    """
    unique_files = {}
    
    for section_id, section in sections.items():
        # Collect CSS files
        for filename, asset in section.content.css_files.items():
            if filename not in unique_files:
                unique_files[filename] = {
                    "content": asset.value,
                    "type": "css"
                }
        
        # Collect JS files
        for filename, asset in section.content.js_files.items():
            if filename not in unique_files:
                unique_files[filename] = {
                    "content": asset.value if asset.value is not None else "",
                    "type": "js"
                }
    
    return unique_files


async def batch_upload_section_files_with_checksum(
    sections: Dict[str, Section],
    s3_dir: str,
    db: Optional[Database] = None,
    filename_prefix: Optional[str] = None,
    overwrite: bool = False,
    bucket_name: str = DEFAULT_S3_BUCKET_NAME,
    bucket_location: str = DEFAULT_S3_REGION,
) -> StatusOr:
    """
    Batch upload CSS and JS files from multiple sections with checksum-based deduplication.
    
    This function:
    1. Collects all unique files across sections (deduplicates in-memory)
    2. For each unique file, checks MongoDB checksum to see if upload is needed
    3. Only uploads files that are new or have changed content
    
    Args:
        sections: Dictionary of section_id -> Section objects
        s3_dir: The directory path in S3 where files will be stored
        db: MongoDB database instance for checksum tracking (optional)
        filename_prefix: Prefix for uploaded filenames (optional)
        overwrite: Whether to force overwrite (bypasses checksum check)
        bucket_name: S3 bucket name
        bucket_location: S3 bucket location/region
        
    Returns:
        StatusOr: Object containing upload status and file URLs mapping
    """
    # Step 1: Collect and deduplicate files across all sections
    unique_files = collect_unique_files_across_sections(sections)
    
    if not unique_files:
        logger.info("[S3 upload] No CSS/JS files to upload")
        return StatusOr(
            response={}, 
            status=True, 
            message="No files to upload"
        )
    
    file_list = list(unique_files.keys())
    logger.info("[S3 upload] Starting batch upload: %s (%d files)", file_list, len(file_list))
    
    # Get S3 client
    client, error = get_s3_client()
    if not client:
        logger.warning(
            "[S3 upload] Failed to get S3 client - check AWS credentials (AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY). "
            "If using .env, ensure it exists and is loaded. Error: %s",
            error,
        )
        hint = (
            "Set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY "
            "in your environment."
        ) if "credentials" in (error or "").lower() else "Check AWS configuration."
        return StatusOr(
            response=None,
            status=False,
            message=f"Failed to get S3 client: {error}. {hint}"
        )
    
    uploaded_files = {}
    skipped_count = 0
    uploaded_count = 0
    
    with tempfile.TemporaryDirectory() as temp_dir:
        for filename, file_info in unique_files.items():
            content = file_info["content"]
            
            # Step 2: Check if we need to upload based on checksum (if DB provided)
            should_upload = True
            cached_url = None
            checksum = None
            
            if db is not None and not overwrite:
                should_upload, checksum = await should_upload_file(
                    db, filename, content, s3_dir
                )
                
                if not should_upload:
                    # File unchanged, use cached URL
                    cached_url = await get_cached_s3_url(db, filename, s3_dir)
                    if cached_url:
                        uploaded_files[filename] = cached_url
                        skipped_count += 1
                        continue
            
            # Step 3: Upload the file
            # Use proper extension so Liquid asset_url (e.g. {{ 'contact-card-form.js' | asset_url }}) can resolve
            file_type = file_info["type"]
            s3_filename = filename
            if file_type == "css" and not filename.lower().endswith(".css"):
                s3_filename = f"{filename}.css"
            elif file_type == "js" and not filename.lower().endswith(".js"):
                s3_filename = f"{filename}.js"
            local_path = os.path.join(temp_dir, s3_filename)
            with open(local_path, "w") as f:
                f.write(content)
            
            print(f"[S3 upload] Uploading (overwrite={overwrite}): {filename} -> {s3_filename}")
            logger.info("[S3 upload] Uploading file: %s -> %s", filename, s3_filename)
            
            # Pass content_type explicitly - Section css_files keys may lack extension (e.g. wwai_base_style)
            content_type = "text/css" if file_info["type"] == "css" else "application/javascript"
            upload_status = upload_file_to_s3(
                client,
                local_path,
                s3_dir,
                filename_prefix,
                bucket_name=bucket_name,
                bucket_location=bucket_location,
                overwrite=overwrite,
                content_type=content_type,
            )
            
            if not upload_status.status:
                logger.warning(
                    "[S3 upload] Failed to upload %s: %s",
                    s3_filename,
                    upload_status.message,
                )
                return StatusOr(
                    response=None,
                    status=False,
                    message=f"Failed to upload {file_info['type'].upper()} file: {filename}. Reason: {upload_status.message}",
                )
            
            s3_url = upload_status.response.get("s3_url")
            logger.info("[S3 upload] Uploaded successfully: %s -> %s", s3_filename, s3_url)
            uploaded_files[filename] = s3_url
            uploaded_count += 1
            
            # Step 4: Update checksum in DB (if provided)
            if db is not None:
                if checksum is None:
                    # Compute checksum if we skipped the check above
                    from template_json_builder.utils.file_checksum_tracker import compute_file_checksum
                    checksum = compute_file_checksum(content)
                await update_file_checksum(db, filename, checksum, s3_dir, s3_url)
    
    message = f"Uploaded {uploaded_count} files, skipped {skipped_count} unchanged files"
    logger.info("[S3 upload] Batch complete: %s", message)
    return StatusOr(
        response=uploaded_files, 
        status=True, 
        message=message
    )


async def batch_get_assets_path_for_sections(
    sections: Dict[str, Section],
    s3_dir: str,
    db: Optional[Database] = None,
    bucket_name: str = DEFAULT_S3_BUCKET_NAME,
    bucket_location: str = DEFAULT_S3_REGION,
) -> StatusOr:
    """
    Batch upload CSS and JS assets for multiple sections with optimization.
    
    Args:
        sections: Dictionary of section_id -> Section objects
        s3_dir: The directory path in S3 where files will be stored
        db: MongoDB database instance for checksum tracking (optional)
        bucket_name: S3 bucket name
        bucket_location: S3 bucket location/region
        
    Returns:
        StatusOr: Upload status and CDN path of assets
    """
    upload_response = await batch_upload_section_files_with_checksum(
        sections,
        s3_dir,
        db=db,
        filename_prefix=None,
        overwrite=False,
        bucket_name=bucket_name,
        bucket_location=bucket_location,
    )
    
    if not upload_response.status:
        return upload_response
    
    assets_cdn_path = generate_s3_url(s3_dir, bucket_name, bucket_location)
    return StatusOr(
        response=assets_cdn_path, 
        status=True, 
        message=f"Batch upload complete: {upload_response.message}"
    )

