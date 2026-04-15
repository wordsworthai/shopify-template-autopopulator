from __future__ import annotations

import os
import json
from typing import Dict, Tuple, Optional, Any, Set

from template_json_builder.config.defaults import DEFAULT_S3_BUCKET_NAME, DEFAULT_S3_REGION


# ============================================================
# Font -> (Element Tokens + Font Manifest)
# ============================================================
# - User selects ONE base font from:
#     '"Londrina Solid", sans-serif',
#     '"Limelight", sans-serif',
#     '"Public Sans", sans-serif',
#     '"Oswald", sans-serif'
#
# - You expand into element roles:
#     text.main_heading
#     text.section_heading
#     text.subheading
#     text.body_text
#     text.auxillary_text
#     button.light
#     button.dark
#
# - Output:
#   A) element_tokens: Dict[(element, key, key_type)] -> Dict with:
#        - font_lookup_key (string)
#        - font_size_px (int)
#   B) fonts_manifest: Dict[font_lookup_key] -> font metadata + font_files
#
# Notes:
# - All styles assumed "normal" (as you said).
# - font_files are generated deterministically as filenames; you can prepend your CDN base URL.
# ============================================================


def font_to_element_tokens_and_manifest(
    base_font: str,
    *,
    cdn_base_url: Optional[str] = None,
    brand_url: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Returns:
      {
        "element_tokens": Dict[(element, key, key_type)] -> {"font_lookup_key": str, "font_size_px": int},
        "fonts": Dict[font_lookup_key] -> { ... metadata ..., "font_files": {...} }
      }
    """

    base_font = _normalize_font_name(base_font)

    allowed = {
        '"Londrina Solid", sans-serif',
        '"Limelight", sans-serif',
        '"Public Sans", sans-serif',
        '"Oswald", sans-serif',
    }
    if base_font not in allowed:
        raise ValueError(f"Unsupported base_font={base_font}. Allowed={sorted(allowed)}")

    display_font, body_font = _choose_font_pair(base_font)
    scale = _typography_scale(display_font=display_font, body_font=body_font)

    # 1) Build element tokens (now referencing lookup keys)
    element_tokens: Dict[Tuple[str, str, str], Dict[str, Any]] = {}
    required_variants: Set[Tuple[str, int, str]] = set()  # (family_css, weight, style)

    def add_token(element: str, key: str, spec_key: str) -> None:
        family_css, style, weight, size_px = scale[spec_key]
        family_name, fallback = _split_css_family(family_css)

        lookup = _font_lookup_key(family_name, weight, style)
        element_tokens[(element, key, "font")] = {
            "font_lookup_key": lookup,
            "font_size_px": size_px,
        }
        required_variants.add((family_css, weight, style))

    add_token("text", "main_heading", "main_heading")
    add_token("text", "section_heading", "section_heading")
    add_token("text", "subheading", "subheading")
    add_token("text", "body_text", "body_text")
    add_token("text", "auxillary_text", "auxillary_text")
    add_token("button", "light", "button_light")
    add_token("button", "dark", "button_dark")

    # 2) Load downloaded fonts mapping if available (looks in same directory as this file)
    downloaded_fonts = _load_downloaded_fonts_mapping()

    # 3) Build fonts manifest for all required variants
    fonts_manifest: Dict[str, Dict[str, Any]] = {}
    for family_css, weight, style in sorted(required_variants, key=lambda x: (x[0], x[1], x[2])):
        family_name, fallback = _split_css_family(family_css)
        lookup = _font_lookup_key(family_name, weight, style)

        # Check if font is downloaded and use CDN paths
        font_files: Dict[str, str] = {}
        if downloaded_fonts and lookup in downloaded_fonts:
            # Use downloaded font with CDN paths
            downloaded_font = downloaded_fonts[lookup]
            cdn_path = downloaded_font.get("cdn_path")
            if cdn_path:
                # Prefer woff2, but also include woff if available
                font_files["woff2"] = cdn_path
                # If there's a woff version, we could add it here, but for now we only have woff2
                # font_files["woff"] = cdn_path.replace(".woff2", ".woff")  # if you have both
        else:
            # Fall back to Google Fonts CSS URL (stored in ttf field for backward compatibility)
            ttf_filename = _ttf_filename(family_name, weight, style)
            ttf_url = _join_cdn(cdn_base_url, ttf_filename) if cdn_base_url else ttf_filename
            font_files["ttf"] = ttf_url

        fonts_manifest[lookup] = {
            "font_lookup_key": lookup,
            "readable_font_lookup_key": lookup,

            "brand_url": brand_url,
            "button_role": None,   # optional: fill later if you want
            "text_role": None,     # optional: fill later if you want

            "readable_font_family": family_name,
            "readable_font_weight": str(weight),
            "readable_font_style": style,

            "font_family": family_name,
            "fallback_font_family": fallback,
            "font_weight": str(weight),
            "font_style": style,

            "font_files": font_files,
        }

    return {
        "element_tokens": element_tokens,
        "fonts": fonts_manifest,
        "version": "v1",
    }


# ============================================================
# Font pairing + scale
# ============================================================

def _choose_font_pair(base_font: str) -> Tuple[str, str]:
    """
    Return (display_font_css, body_font_css) using ONLY allowed fonts.
    """
    if base_font == '"Public Sans", sans-serif':
        return '"Oswald", sans-serif', '"Public Sans", sans-serif'
    if base_font == '"Oswald", sans-serif':
        return '"Oswald", sans-serif', '"Oswald", sans-serif'
    if base_font == '"Limelight", sans-serif':
        return '"Limelight", sans-serif', '"Public Sans", sans-serif'
    if base_font == '"Londrina Solid", sans-serif':
        return '"Londrina Solid", sans-serif', '"Public Sans", sans-serif'
    return base_font, '"Public Sans", sans-serif'


def _typography_scale(*, display_font: str, body_font: str) -> Dict[str, Tuple[str, str, int, int]]:
    """
    token -> (family_css, style, weight, size_px)
    All styles assumed "normal".
    """

    def heading_weight(f: str) -> int:
        return 400 if f in {'"Limelight", sans-serif', '"Londrina Solid", sans-serif'} else 600

    def subheading_weight(f: str) -> int:
        return 500 if f in {'"Public Sans", sans-serif', '"Oswald", sans-serif'} else 400

    def body_weight(_: str) -> int:
        return 400

    # Sizes (px) aligned to your examples
    main_h = 46 if display_font == '"Londrina Solid", sans-serif' else 36
    section_h = 36
    sub_h = 20
    body = 20
    aux = 14
    btn = 16

    return {
        "main_heading": (display_font, "normal", heading_weight(display_font), main_h),
        "section_heading": (display_font, "normal", heading_weight(display_font), section_h),
        "subheading": (body_font, "normal", subheading_weight(body_font), sub_h),
        "body_text": (body_font, "normal", body_weight(body_font), body),
        "auxillary_text": (body_font, "normal", 600 if body_font in {'"Public Sans", sans-serif', '"Oswald", sans-serif'} else 400, aux),
        "button_light": (body_font, "normal", 600 if body_font in {'"Public Sans", sans-serif', '"Oswald", sans-serif'} else 400, btn),
        "button_dark": (body_font, "normal", 600 if body_font in {'"Public Sans", sans-serif', '"Oswald", sans-serif'} else 400, btn),
    }


# ============================================================
# Normalization + helpers
# ============================================================

def _normalize_font_name(font: str) -> str:
    font = font.strip()
    aliases = {
        "Londrina Solid": '"Londrina Solid", sans-serif',
        '"Londrina Solid"': '"Londrina Solid", sans-serif',
        '"Londrina Solid", sans-serif': '"Londrina Solid", sans-serif',

        "Limelight": '"Limelight", sans-serif',
        '"Limelight"': '"Limelight", sans-serif',
        '"Limelight", sans-serif': '"Limelight", sans-serif',

        "Public Sans": '"Public Sans", sans-serif',
        '"Public Sans"': '"Public Sans", sans-serif',
        '"Public Sans", sans-serif': '"Public Sans", sans-serif',

        "Oswald": '"Oswald", sans-serif',
        '"Oswald"': '"Oswald", sans-serif',
        '"Oswald", sans-serif': '"Oswald", sans-serif',
    }
    return aliases.get(font, font)


def _split_css_family(family_css: str) -> Tuple[str, str]:
    """
    Input:  '"Public Sans", sans-serif'
    Output: ('Public Sans', 'sans-serif')
    """
    parts = [p.strip() for p in family_css.split(",")]
    if not parts:
        return family_css, "sans-serif"

    primary = parts[0].strip()
    if primary.startswith('"') and primary.endswith('"'):
        primary = primary[1:-1]

    fallback = parts[1].strip() if len(parts) > 1 else "sans-serif"
    return primary, fallback


def _font_lookup_key(family_name: str, weight: int, style: str) -> str:
    return f"{family_name}|{weight}|{style}"


def _sanitize_for_filename(s: str) -> str:
    # "Public Sans" -> "PublicSans", "Londrina Solid" -> "LondrinaSolid"
    return "".join(ch for ch in s if ch.isalnum())


def _ttf_filename(family_name: str, weight: int, style: str) -> str:
    fam = _sanitize_for_filename(family_name)
    return _google_fonts_css_url(family_name, weight, style)


def _join_cdn(cdn_base_url: Optional[str], filename: str) -> str:
    """Join CDN base URL with filename."""
    if cdn_base_url:
        return f"{cdn_base_url.rstrip('/')}/{filename}"
    return filename


def _load_downloaded_fonts_mapping() -> Optional[Dict[str, Dict[str, Any]]]:
    """
    Load the downloaded fonts mapping from fonts_index.json.
    Looks for downloaded_fonts/fonts_index.json in the same directory as this file.
    
    Returns:
        Dict mapping font_lookup_key to font metadata with CDN paths, or None if not found.
    """
    # Look for downloaded_fonts/fonts_index.json in the same directory as font_utils.py
    current_file_dir = os.path.dirname(os.path.abspath(__file__))
    fonts_index_path = os.path.join(current_file_dir, "downloaded_fonts", "fonts_index.json")
    
    if not os.path.exists(fonts_index_path):
        return None
    
    try:
        with open(fonts_index_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data.get("fonts_by_lookup_key", {})
    except (json.JSONDecodeError, IOError):
        return None


def _google_fonts_css_url(family_name: str, weight: int, style: str) -> str:
    """
    Returns a Google Fonts CSS URL for the given font variant.
    Style is assumed 'normal' (as per your system).
    """

    if style != "normal":
        raise ValueError("Only normal font-style is supported for Google Fonts mapping.")

    family_query = family_name.replace(" ", "+")

    # Map supported families to allowed weights
    WEIGHT_MAP = {
        "Public Sans": [400, 500, 600],
        "Oswald": [400, 500, 600],
        "Limelight": [400],
        "Londrina Solid": [400],
    }

    if family_name not in WEIGHT_MAP:
        raise ValueError(f"Unsupported Google Font family: {family_name}")

    if weight not in WEIGHT_MAP[family_name]:
        raise ValueError(
            f"Unsupported weight {weight} for {family_name}. "
            f"Allowed: {WEIGHT_MAP[family_name]}"
        )

    # Single-weight request keeps CSS small and deterministic
    return (
        "https://fonts.googleapis.com/css2"
        f"?family={family_query}:wght@{weight}"
        "&display=swap"
    )


# ============================================================
# Font Download and Validation Workflow
# ============================================================

def ensure_fonts_downloaded_and_validate(
    base_font: str,
    *,
    cdn_base_url: Optional[str] = None,
    brand_url: Optional[str] = None,
    download_fonts: bool = True,
    upload_to_s3: bool = True,
    s3_dir: str = "fonts/google_fonts",
    bucket_name: str = DEFAULT_S3_BUCKET_NAME,
    bucket_location: str = DEFAULT_S3_REGION,
    aws_access_key_id: Optional[str] = None,
    aws_secret_access_key: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Step-by-step function to handle font downloading and validation.
    
    Workflow:
    1. Get font mapping for the given base_font
    2. Check if CDN paths are being used (fonts are downloaded)
    3. If not downloaded and download_fonts=True:
       a. Download all required fonts locally
       b. Optionally upload to S3
    4. Re-run font mapping to get updated CDN paths
    5. Validate that CDN paths are now being used
    
    Args:
        base_font: Base font CSS string (e.g., '"Londrina Solid", sans-serif')
        cdn_base_url: Optional CDN base URL (for fallback)
        brand_url: Optional brand URL
        download_fonts: Whether to download fonts if not found (default: True)
        upload_to_s3: Whether to upload fonts to S3 (default: True)
        s3_dir: S3 directory path for fonts
        bucket_name: S3 bucket name
        bucket_location: S3 bucket location/region
        aws_access_key_id: Optional AWS access key
        aws_secret_access_key: Optional AWS secret key
    
    Returns:
        Dict with:
            - "font_mapping": The final font mapping result
            - "fonts_downloaded": Whether fonts were downloaded in this run
            - "validation": Validation results
            - "steps": List of steps executed
    
    Example:
        >>> result = ensure_fonts_downloaded_and_validate('"Londrina Solid", sans-serif')
        >>> print(result["validation"]["all_using_cdn"])
        True
    """
    steps = []
    fonts_downloaded = False
    
    # Step 1: Get initial font mapping
    steps.append("Step 1: Getting font mapping...")
    font_mapping = font_to_element_tokens_and_manifest(
        base_font=base_font,
        cdn_base_url=cdn_base_url,
        brand_url=brand_url,
    )
    
    # Step 2: Check if CDN paths are being used
    steps.append("Step 2: Checking if fonts are downloaded (CDN paths in use)...")
    fonts_using_cdn = []
    fonts_using_google = []
    
    for lookup_key, font_info in font_mapping["fonts"].items():
        font_files = font_info.get("font_files", {})
        if "woff2" in font_files or "woff" in font_files:
            fonts_using_cdn.append(lookup_key)
        elif "ttf" in font_files:
            fonts_using_google.append(lookup_key)
    
    all_using_cdn = len(fonts_using_google) == 0
    
    if all_using_cdn:
        steps.append(f"✓ All {len(fonts_using_cdn)} fonts are using CDN paths. No download needed.")
        return {
            "font_mapping": font_mapping,
            "fonts_downloaded": False,
            "validation": {
                "all_using_cdn": True,
                "fonts_using_cdn": fonts_using_cdn,
                "fonts_using_google": fonts_using_google,
                "total_fonts": len(font_mapping["fonts"]),
            },
            "steps": steps,
        }
    
    # Step 3: Download fonts if needed
    if not download_fonts:
        steps.append("⚠ Fonts not downloaded, but download_fonts=False. Skipping download.")
        return {
            "font_mapping": font_mapping,
            "fonts_downloaded": False,
            "validation": {
                "all_using_cdn": False,
                "fonts_using_cdn": fonts_using_cdn,
                "fonts_using_google": fonts_using_google,
                "total_fonts": len(font_mapping["fonts"]),
            },
            "steps": steps,
        }
    
    steps.append(f"Step 3: Downloading {len(fonts_using_google)} missing fonts...")
    
    try:
        # Import here to avoid circular dependency
        from template_json_builder.ipsum_lorem_agents.default_content_provider.default_palette_builder.palette_map_utils.google_font_download_utils import (
            build_local_google_fonts_mapping,
        )
        
        # Get all supported base fonts (we need to download all of them)
        SUPPORTED_BASE_FONTS = [
            '"Londrina Solid", sans-serif',
            '"Limelight", sans-serif',
            '"Public Sans", sans-serif',
            '"Oswald", sans-serif',
        ]
        
        # Determine output directory (same as where font_utils.py looks for fonts)
        current_file_dir = os.path.dirname(os.path.abspath(__file__))
        output_dir = os.path.join(current_file_dir, "downloaded_fonts")
        
        steps.append(f"  Downloading to: {output_dir}")
        if upload_to_s3:
            steps.append(f"  Uploading to S3: s3://{bucket_name}/{s3_dir}")
        
        # Download fonts
        mapping = build_local_google_fonts_mapping(
            SUPPORTED_BASE_FONTS,
            output_dir=output_dir,
            prefer_format="woff2",
            upload_to_s3=upload_to_s3,
            s3_dir=s3_dir,
            bucket_name=bucket_name,
            bucket_location=bucket_location,
            aws_access_key_id=aws_access_key_id,
            aws_secret_access_key=aws_secret_access_key,
        )
        
        fonts_downloaded = True
        steps.append(f"✓ Successfully downloaded {len(mapping['fonts_by_lookup_key'])} fonts")
        
    except Exception as e:
        steps.append(f"✗ Error downloading fonts: {e}")
        return {
            "font_mapping": font_mapping,
            "fonts_downloaded": False,
            "validation": {
                "all_using_cdn": False,
                "fonts_using_cdn": fonts_using_cdn,
                "fonts_using_google": fonts_using_google,
                "total_fonts": len(font_mapping["fonts"]),
                "error": str(e),
            },
            "steps": steps,
        }
    
    # Step 4: Re-run font mapping to get updated CDN paths
    steps.append("Step 4: Re-running font mapping with downloaded fonts...")
    font_mapping = font_to_element_tokens_and_manifest(
        base_font=base_font,
        cdn_base_url=cdn_base_url,
        brand_url=brand_url,
    )
    
    # Step 5: Validate that CDN paths are now being used
    steps.append("Step 5: Validating CDN paths...")
    fonts_using_cdn_after = []
    fonts_using_google_after = []
    
    for lookup_key, font_info in font_mapping["fonts"].items():
        font_files = font_info.get("font_files", {})
        if "woff2" in font_files or "woff" in font_files:
            fonts_using_cdn_after.append(lookup_key)
        elif "ttf" in font_files:
            fonts_using_google_after.append(lookup_key)
    
    all_using_cdn_after = len(fonts_using_google_after) == 0
    
    if all_using_cdn_after:
        steps.append(f"✓ Validation passed: All {len(fonts_using_cdn_after)} fonts are now using CDN paths")
    else:
        steps.append(f"⚠ Validation warning: {len(fonts_using_google_after)} fonts still using Google Fonts URLs")
    
    return {
        "font_mapping": font_mapping,
        "fonts_downloaded": fonts_downloaded,
        "validation": {
            "all_using_cdn": all_using_cdn_after,
            "fonts_using_cdn": fonts_using_cdn_after,
            "fonts_using_google": fonts_using_google_after,
            "total_fonts": len(font_mapping["fonts"]),
            "before": {
                "fonts_using_cdn": len(fonts_using_cdn),
                "fonts_using_google": len(fonts_using_google),
            },
            "after": {
                "fonts_using_cdn": len(fonts_using_cdn_after),
                "fonts_using_google": len(fonts_using_google_after),
            },
        },
        "steps": steps,
    }