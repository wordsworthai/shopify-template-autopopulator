from typing import List, Tuple, Optional, Literal
from uuid import uuid4
from template_json_builder.models.autopop_dataclasses.prompt_spec.prompt_dataclasses_media import ShopifyImageObject, ShopifyVideoSource, ShopifyVideoObject

# ---------- small utils ----------
def _aspect_ratio(w: int, h: int) -> float:
    if not (isinstance(w, int) and isinstance(h, int) and w > 0 and h > 0):
        raise ValueError("width and height must be positive integers")
    return round(w / h, 6)

def _scaled_h(target_w: int, ar: float) -> int:
    return max(1, int(round(target_w / ar)))

def make_placeholder_image(
    width: int,
    height: int,
    *,
    alt: str = "Placeholder image",
    id_prefix: str = "img",
    src_base: str = "https://placehold.co",
    fmt: str = "png",
    text: Optional[str] = None,
) -> ShopifyImageObject:
    query = f"?text={text}" if text else ""
    src = f"{src_base}/{width}x{height}.{fmt}{query}"
    # Optionally add url to the image object. This will be used for preview image
    # used inside a video.
    return ShopifyImageObject(
        alt=alt,
        aspect_ratio=_aspect_ratio(width, height),
        height=height,
        id=f"{id_prefix}_{uuid4().hex}",
        src=src,
        width=width,
        url=src,
    )

# ---------- core: two variants, pick closest ----------
VariantName = Literal["desktop", "mobile"]

def select_video_variant_for_slot(
    slot_width: int,
    slot_height: int,
    *,
    desktop_ar: float = 16/9,
    mobile_ar: float = 9/16,
) -> Tuple[VariantName, float, float]:
    """
    Returns (variant, delta_desktop, delta_mobile) where deltas are absolute AR differences.
    """
    slot_ar = slot_width / slot_height
    d_delta = abs(slot_ar - desktop_ar)
    m_delta = abs(slot_ar - mobile_ar)
    return ("desktop", d_delta, m_delta) if d_delta <= m_delta else ("mobile", d_delta, m_delta)

def make_placeholder_video_variant(
    slot_width: int,
    slot_height: int,
    variant: VariantName,
    *,
    alt: str = "Placeholder video",
    id_prefix: str = "vid",
    preview_src_base: str = "https://placehold.co",
    preview_fmt: str = "png",
    filename_prefix: str = "placeholder",
    # variant-specific rendition widths (you can tweak)
    desktop_widths: List[int] = (1920, 1280, 854),
    mobile_widths: List[int]  = (1080, 720, 480),
    # sample URLs; swap to your CDN later
    mp4_url_desktop: str = "https://samplelib.com/lib/preview/mp4/sample-5s.mp4",
    webm_url_desktop: str = "https://samplelib.com/lib/preview/webm/sample-5s.webm",
    mp4_url_mobile: str  = "https://videos.pexels.com/video-files/29955607/12855377_1440_2560_50fps.mp4",
    webm_url_mobile: str  = "https://videos.pexels.com/video-files/29955607/12855377_1440_2560_50fps.mp4",
) -> ShopifyVideoObject:
    """
    Builds a ShopifyVideoObject for the requested variant. Heights of sources are
    computed to preserve the requested slot aspect ratio.
    """
    ar = _aspect_ratio(slot_width, slot_height)

    preview = make_placeholder_image(
        slot_width,
        slot_height,
        alt=f"{alt} (preview)",
        id_prefix="preview",
        src_base=preview_src_base,
        fmt=preview_fmt,
        text="Video+Preview",
    )

    if variant == "desktop":
        widths = list(desktop_widths)
        mp4_url, webm_url = mp4_url_desktop, webm_url_desktop
    else:
        widths = list(mobile_widths)
        mp4_url, webm_url = mp4_url_mobile, webm_url_mobile

    sources: List[ShopifyVideoSource] = []
    for w in widths:
        h = _scaled_h(w, ar)
        sources.append(ShopifyVideoSource(format="mp4",  width=w, height=h, mime_type="video/mp4",  url=mp4_url))
        sources.append(ShopifyVideoSource(format="webm", width=w, height=h, mime_type="video/webm", url=webm_url))

    return ShopifyVideoObject(
        filename=f"{filename_prefix}-{variant}-{slot_width}x{slot_height}.mp4",
        alt=alt,
        aspect_ratio=ar,
        id=f"{id_prefix}_{uuid4().hex}",
        preview_image=preview,
        sources=sources,
    )

def make_responsive_placeholder_video(
    slot_width: int,
    slot_height: int,
    **kwargs,
) -> Tuple[ShopifyVideoObject, VariantName]:
    """
    Chooses the closer of the two default variants (desktop 16:9 vs mobile 9:16)
    based on the slot aspect ratio, builds it, and returns (video, chosen_variant).
    """
    variant, _, _ = select_video_variant_for_slot(slot_width, slot_height)
    video = make_placeholder_video_variant(slot_width, slot_height, variant, **kwargs)
    return video, variant
