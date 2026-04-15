"""
Environment-driven defaults for optional cloud resources.

Set ``S3_BUCKET_NAME`` and ``AWS_DEFAULT_REGION`` (or ``S3_BUCKET_REGION``) when using S3 uploads.
Placeholders are safe for open source; replace with your own bucket before production use.
"""
from __future__ import annotations

import os

DEFAULT_S3_BUCKET_NAME: str = os.environ.get("S3_BUCKET_NAME", "your-bucket-name")
DEFAULT_S3_REGION: str = os.environ.get(
    "AWS_DEFAULT_REGION",
    os.environ.get("S3_BUCKET_REGION", "us-east-1"),
)
