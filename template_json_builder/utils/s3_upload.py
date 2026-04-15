"""
S3 upload utilities.
Adapted from bundle_pipeline_pkg.upload_utils.upload_to_s3 to be independent.
"""
import boto3
from botocore.exceptions import NoCredentialsError, PartialCredentialsError
import os
from typing import Optional, Tuple, Any
from dotenv import load_dotenv
from template_json_builder.config.defaults import DEFAULT_S3_BUCKET_NAME, DEFAULT_S3_REGION
from template_json_builder.models.status_or import StatusOr

# Load environment variables from .env file (caller should load from project root first)
load_dotenv()


def get_s3_client(
    access_key_id: Optional[str] = None,
    secret_access_key: Optional[str] = None
) -> Tuple[Any, Optional[str]]:
    """
    Get boto3 S3 client.
    
    Args:
        access_key_id: AWS access key ID (if None, will use environment variables)
        secret_access_key: AWS secret access key (if None, will use environment variables)
    
    Returns:
        Tuple of (client, error). client is None if error occurred.
    """
    if access_key_id is None:
        access_key_id = os.getenv("AWS_ACCESS_KEY_ID")
    if secret_access_key is None:
        secret_access_key = os.getenv("AWS_SECRET_ACCESS_KEY")
    
    if not access_key_id or not secret_access_key:
        return None, "AWS credentials not found in environment variables"

    try:
        client = boto3.client(
            "s3",
            aws_access_key_id=access_key_id,
            aws_secret_access_key=secret_access_key,
        )
        return client, None
    except (NoCredentialsError, PartialCredentialsError) as e:
        return None, str(e)


def infer_mime_type(filename: str) -> str:
    """Infer MIME type from filename."""
    filename_lower = filename.lower()
    
    # Video types
    if filename_lower.endswith(".mp4"):
        return "video/mp4"
    elif filename_lower.endswith(".webm"):
        return "video/webm"
    elif filename_lower.endswith(".mov"):
        return "video/quicktime"
    
    # Image types
    elif filename_lower.endswith((".jpg", ".jpeg")):
        return "image/jpeg"
    elif filename_lower.endswith(".png"):
        return "image/png"
    elif filename_lower.endswith(".webp"):
        return "image/webp"
    elif filename_lower.endswith(".svg"):
        return "image/svg+xml"
    elif filename_lower.endswith(".gif"):
        return "image/gif"
    
    # CSS/JS
    elif filename_lower.endswith(".css"):
        return "text/css"
    elif filename_lower.endswith(".js"):
        return "application/javascript"
    
    # Fonts
    elif filename_lower.endswith(".woff"):
        return "font/woff"
    elif filename_lower.endswith(".woff2"):
        return "font/woff2"
    elif filename_lower.endswith(".ttf"):
        return "font/ttf"
    elif filename_lower.endswith(".otf"):
        return "font/otf"
    
    # Other
    elif filename_lower.endswith(".html"):
        return "text/html"
    elif filename_lower.endswith(".json"):
        return "application/json"
    elif filename_lower.endswith(".txt"):
        return "text/plain"
    else:
        raise ValueError(f"Unsupported file type: {filename}")


def s3_file_exists(client: Any, bucket_name: str, s3_filename: str) -> bool:
    """Check if a file exists in S3."""
    try:
        client.head_object(Bucket=bucket_name, Key=s3_filename)
        return True
    except client.exceptions.NoSuchKey:
        return False
    except Exception:
        return False


def _generate_s3_url(bucket_name: str, s3_filename: str, bucket_location: str) -> str:
    """Generate S3 URL from bucket name, filename, and location."""
    return f"https://{bucket_name}.s3.{bucket_location}.amazonaws.com/{s3_filename}"


def generate_s3_url(
    s3_filename: str,
    bucket_name: str,
    bucket_location: str
) -> str:
    """
    Generate S3 URL for a file.
    
    Args:
        s3_filename: S3 file path
        bucket_name: S3 bucket name
        bucket_location: S3 bucket location/region
    
    Returns:
        S3 URL string
    """
    return _generate_s3_url(bucket_name, s3_filename, bucket_location)


def upload_file_to_s3(
    client: Any,
    local_filename: str,
    s3_file_dir: str,
    filename_prefix: Optional[str] = None,
    bucket_name: str = DEFAULT_S3_BUCKET_NAME,
    bucket_location: str = DEFAULT_S3_REGION,
    overwrite: bool = False,
    content_type: Optional[str] = None,
) -> StatusOr:
    """
    Upload a file to an S3 bucket.

    Args:
        client: The boto3 S3 client
        local_filename: The local path to the file
        s3_file_dir: The directory in the S3 bucket where the file will be stored
        filename_prefix: A prefix to add to the file name in S3 (optional)
        bucket_name: The name of the S3 bucket
        bucket_location: The S3 bucket location/region
        overwrite: Whether to overwrite existing files
        content_type: MIME type of the file (if None, will be inferred)
    
    Returns:
        StatusOr object indicating success or failure, and a message.
    """
    base_filename = os.path.basename(local_filename)
    filename = (
        f"{filename_prefix}_{base_filename}" if filename_prefix else base_filename
    )
    s3_filename = os.path.join(s3_file_dir, filename).replace("\\", "/")

    # Check if file already exists (if not overwriting)
    if not overwrite and s3_file_exists(client, bucket_name, s3_filename):
        s3_url = _generate_s3_url(bucket_name, s3_filename, bucket_location)
        return StatusOr(
            response={"s3_url": s3_url},
            status=True,
            message="File already exists",
        )

    try:
        # Infer content type if not provided
        if content_type is None:
            content_type = infer_mime_type(local_filename)

        # Upload the file (overwrite=True: always upload; overwrite=False: skip if exists)
        extra_args = {"ContentType": content_type}
        if overwrite:
            extra_args["CacheControl"] = "no-cache, no-store, must-revalidate"
        client.upload_file(
            local_filename,
            bucket_name,
            s3_filename,
            ExtraArgs=extra_args
        )
        
        s3_url = _generate_s3_url(bucket_name, s3_filename, bucket_location)
        return StatusOr(
            response={"s3_url": s3_url},
            status=True,
            message="Uploaded",
        )
    except FileNotFoundError:
        return StatusOr(response=None, status=False, message="The file was not found")
    except NoCredentialsError:
        return StatusOr(
            response=None, status=False, message="Credentials not available"
        )
    except Exception as e:
        return StatusOr(
            response=None, status=False, message=f"Upload failed: {str(e)}"
        )

