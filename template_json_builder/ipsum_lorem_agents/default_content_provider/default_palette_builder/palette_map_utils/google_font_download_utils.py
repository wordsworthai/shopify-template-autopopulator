from __future__ import annotations

import os
import re
import json
import requests
from typing import Any, Dict, List, Optional, Set, Tuple

# You already have this:
# from template_json_builder...font_utils import font_to_element_tokens_and_manifest
# (Keep your import as-is in your project.)
from template_json_builder.ipsum_lorem_agents.default_content_provider.default_palette_builder.palette_map_utils.font_utils import (
    font_to_element_tokens_and_manifest,
)
from template_json_builder.config.defaults import DEFAULT_S3_BUCKET_NAME, DEFAULT_S3_REGION
from template_json_builder.utils.s3_upload import (
    get_s3_client,
    upload_file_to_s3,
    generate_s3_url,
)

# ============================================================
# Google Fonts downloader + local mapping builder
# ============================================================
# Goal:
# - You pass SUPPORTED_BASE_FONTS (list of base font CSS strings)
# - We compute the union of all required font variants from
#   font_to_element_tokens_and_manifest(...)
# - We download all referenced woff2 files locally
# - We return a mapping: font_lookup_key -> local file metadata
#
# Notes:
# - This assumes your manifest currently stores Google CSS URL in font_files["ttf"]
#   (as you repurposed _ttf_filename() to return the Google CSS URL).
# - If you later rename that field to font_files["google_css"], change one line below.
# ============================================================

# Match @font-face blocks - handle nested braces and comments
FONT_FACE_RE = re.compile(
    r'@font-face\s*\{([^}]*)\}',
    re.IGNORECASE | re.DOTALL,
)

# Separate patterns to extract properties from the @font-face content
FONT_FAMILY_RE = re.compile(r'font-family\s*:\s*["\']([^"\']+)["\']', re.IGNORECASE)
FONT_STYLE_RE = re.compile(r'font-style\s*:\s*([^;]+)', re.IGNORECASE)
FONT_WEIGHT_RE = re.compile(r'font-weight\s*:\s*(\d+)', re.IGNORECASE)
# Match src property - handle multiple url() entries and different quote styles
# Pattern matches: src: url(...) format('woff2') or src: url(...) format("woff2") or format('truetype')
# Handles whitespace including newlines between url() and format()
# Note: Google Fonts may return truetype when accessed without proper User-Agent
SRC_URL_RE = re.compile(
    r'url\(([^)]+)\)\s+format\(["\']?(woff2|woff|truetype)["\']?\)',
    re.IGNORECASE | re.DOTALL
)


def build_local_google_fonts_mapping(
    supported_base_fonts: List[str],
    *,
    output_dir: str,
    prefer_format: str = "woff2",  # "woff2" or "woff"
    timeout: int = 15,
    write_index_json: bool = True,
    upload_to_s3: bool = False,
    s3_dir: Optional[str] = None,
    bucket_name: str = DEFAULT_S3_BUCKET_NAME,
    bucket_location: str = DEFAULT_S3_REGION,
    aws_access_key_id: Optional[str] = None,
    aws_secret_access_key: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Computes required fonts (family/weight/style) across all supported base fonts,
    downloads them locally, optionally uploads to S3, and returns a mapping you can plug into your manifest step later.

    Args:
        supported_base_fonts: List of base font CSS strings
        output_dir: Local directory to download fonts to
        prefer_format: Preferred font format ("woff2" or "woff")
        timeout: Request timeout in seconds
        write_index_json: Whether to write fonts_index.json file
        upload_to_s3: Whether to upload fonts to S3
        s3_dir: S3 directory path (e.g., "fonts/google_fonts")
        bucket_name: S3 bucket name
        bucket_location: S3 bucket location/region
        aws_access_key_id: AWS access key (optional, uses env vars if not provided)
        aws_secret_access_key: AWS secret key (optional, uses env vars if not provided)

    Returns:
      {
        "fonts_by_lookup_key": {
          "Public Sans|400|normal": {
            "font_family": "Public Sans",
            "font_weight": "400",
            "font_style": "normal",
            "format": "woff2",
            "filename": "PublicSans-400-normal.woff2",
            "local_path": "/abs/path/...",
            "source_url": "https://fonts.gstatic.com/....woff2",
            "google_css_url": "https://fonts.googleapis.com/css2?family=Public+Sans:wght@400&display=swap",
            "cdn_path": "https://bucket.s3.region.amazonaws.com/fonts/google_fonts/PublicSans-400-normal.woff2"  # if uploaded
          },
          ...
        },
        "all_google_css_urls": [...],
        "download_dir": "/abs/path/output_dir"
      }
    """
    if prefer_format not in {"woff2", "woff"}:
        raise ValueError("prefer_format must be 'woff2' or 'woff'")

    os.makedirs(output_dir, exist_ok=True)
    output_dir_abs = os.path.abspath(output_dir)

    # 1) Collect all Google CSS URLs we need (union)
    all_google_css_urls: Set[str] = set()

    for base in supported_base_fonts:
        result = font_to_element_tokens_and_manifest(base_font=base, cdn_base_url=None, brand_url=None)
        fonts_manifest: Dict[str, Dict[str, Any]] = result["fonts"]

        for _, font_obj in fonts_manifest.items():
            font_files = font_obj.get("font_files", {})
            google_css_url = font_files.get("ttf")  # CHANGE THIS to "google_css" if you rename later
            if isinstance(google_css_url, str) and google_css_url.startswith("https://fonts.googleapis.com/css2"):
                all_google_css_urls.add(google_css_url)

    if not all_google_css_urls:
        raise RuntimeError("No Google Fonts CSS URLs found from font_to_element_tokens_and_manifest() output.")

    # 2) Download all font variants referenced by those CSS URLs
    fonts_by_lookup_key: Dict[str, Dict[str, str]] = {}

    for css_url in sorted(all_google_css_urls):
        try:
            entries = _download_fonts_from_google_css_url(
                google_css_url=css_url,
                output_dir=output_dir_abs,
                prefer_format=prefer_format,
                timeout=timeout,
            )
        except Exception as e:
            # Log the error but continue with other URLs
            import warnings
            warnings.warn(f"Failed to download fonts from {css_url}: {e}")
            continue

        for e in entries:
            lookup_key = f'{e["font_family"]}|{e["font_weight"]}|{e["font_style"]}'
            # If the same lookup key appears from multiple CSS URLs, keep the first (or overwrite; either is fine)
            if lookup_key not in fonts_by_lookup_key:
                fonts_by_lookup_key[lookup_key] = e

    # 3) Upload to S3 if requested
    if upload_to_s3:
        if s3_dir is None:
            raise ValueError("s3_dir must be provided when upload_to_s3=True")
        
        s3_client, error = get_s3_client(
            access_key_id=aws_access_key_id,
            secret_access_key=aws_secret_access_key
        )
        if error:
            raise RuntimeError(f"Failed to get S3 client: {error}")
        
        for lookup_key, font_info in fonts_by_lookup_key.items():
            local_path = font_info["local_path"]
            filename = font_info["filename"]
            
            # Upload to S3
            result = upload_file_to_s3(
                client=s3_client,
                local_filename=local_path,
                s3_file_dir=s3_dir,
                bucket_name=bucket_name,
                bucket_location=bucket_location,
                overwrite=False,
            )
            
            if result.status:
                # Add CDN path to font info
                font_info["cdn_path"] = result.response["s3_url"]
            else:
                raise RuntimeError(f"Failed to upload {filename} to S3: {result.message}")

    payload: Dict[str, Any] = {
        "fonts_by_lookup_key": fonts_by_lookup_key,
        "all_google_css_urls": sorted(all_google_css_urls),
        "download_dir": output_dir_abs,
    }

    if write_index_json:
        index_path = os.path.join(output_dir_abs, "fonts_index.json")
        with open(index_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, sort_keys=True)
        payload["index_json_path"] = index_path

    return payload


def _download_fonts_from_google_css_url(
    *,
    google_css_url: str,
    output_dir: str,
    prefer_format: str,
    timeout: int,
) -> List[Dict[str, str]]:
    """
    Fetch CSS, parse @font-face blocks, download preferred format (woff2/woff),
    return a list of entries.
    """
    css = _fetch_text(google_css_url, timeout=timeout)

    # Parse all face blocks
    matches = list(FONT_FACE_RE.finditer(css))
    if not matches:
        raise RuntimeError(f"No @font-face entries found in Google CSS: {google_css_url}")

    # Group by (family, weight, style) and pick best format (prefer woff2)
    # There can be multiple @font-face blocks with different unicode-range subsets.
    # For "simple hosting", we usually download the default latin subset you see first.
    # If you want ALL unicode subsets, we can store multiple files per lookup key.
    picked: Dict[Tuple[str, str, str], Dict[str, str]] = {}

    for m in matches:
        content = m.group(1)  # Get the content inside the braces
        
        # Extract properties using individual regex patterns
        family_match = FONT_FAMILY_RE.search(content)
        style_match = FONT_STYLE_RE.search(content)
        weight_match = FONT_WEIGHT_RE.search(content)
        src_matches = list(SRC_URL_RE.finditer(content))
        
        if not family_match or not style_match or not weight_match or not src_matches:
            # Skip malformed @font-face blocks
            continue
        
        family = family_match.group(1).strip()
        style = style_match.group(1).strip()
        weight = weight_match.group(1).strip()
        
        # Find the src URL with the preferred format, or fall back to any format
        # Skip truetype if we can get woff2/woff
        url = None
        fmt = None
        
        # First, try to find preferred format (woff2 or woff)
        for src_match in src_matches:
            src_fmt = src_match.group(2).lower()
            if src_fmt == prefer_format:
                url = src_match.group(1).strip()
                fmt = src_fmt
                break
        
        # If preferred format not found, try the other woff format
        if url is None:
            other_woff = "woff" if prefer_format == "woff2" else "woff2"
            for src_match in src_matches:
                src_fmt = src_match.group(2).lower()
                if src_fmt == other_woff:
                    url = src_match.group(1).strip()
                    fmt = src_fmt
                    break
        
        # If still not found, use the first available (might be truetype)
        if url is None and src_matches:
            url = src_matches[0].group(1).strip()
            fmt = src_matches[0].group(2).lower()
            # If we got truetype, skip it (we prefer woff2/woff)
            if fmt == "truetype" and url.endswith(".ttf"):
                # Skip truetype format - we prefer woff2/woff for web use
                continue

        if url is None:
            continue

        key = (family, weight, style)

        # Choose preferred format if both present
        if key not in picked:
            picked[key] = {"family": family, "weight": weight, "style": style, "url": url, "fmt": fmt}
        else:
            # upgrade to preferred format if needed
            if picked[key]["fmt"] != prefer_format and fmt == prefer_format:
                picked[key] = {"family": family, "weight": weight, "style": style, "url": url, "fmt": fmt}

    results: List[Dict[str, str]] = []
    for (family, weight, style), info in picked.items():
        safe_family = "".join(c for c in family if c.isalnum())
        ext = "woff2" if info["fmt"] == "woff2" else "woff"
        filename = f"{safe_family}-{weight}-{style}.{ext}"
        local_path = os.path.join(output_dir, filename)

        if not os.path.exists(local_path):
            bin_data = _fetch_bytes(info["url"], timeout=timeout)
            with open(local_path, "wb") as f:
                f.write(bin_data)

        results.append(
            {
                "font_family": family,
                "font_weight": weight,
                "font_style": style,
                "format": info["fmt"],
                "filename": filename,
                "local_path": os.path.abspath(local_path),
                "source_url": info["url"],
                "google_css_url": google_css_url,
            }
        )

    return results


def _fetch_text(url: str, *, timeout: int) -> str:
    # Use a modern browser User-Agent to get woff2 format from Google Fonts
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    resp = requests.get(url, timeout=timeout, headers=headers)
    resp.raise_for_status()
    return resp.text


def _fetch_bytes(url: str, *, timeout: int) -> bytes:
    resp = requests.get(url, timeout=timeout, headers={"User-Agent": "Mozilla/5.0"})
    resp.raise_for_status()
    return resp.content