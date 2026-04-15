from typing import List, Optional, Dict, Tuple
import random
from template_json_builder.models.autopop_dataclasses.prompt_spec.prompt_dataclasses_media import SectionImageElementAutopopInputModel, Device, MediaDeviceSpecificMetadata, SectionMediaElementAutopopInputEntry, SectionImageElementAutopopOutputModel, SectionImageElementAutopopOutputEntry, SectionVideoElementAutopopInputModel, SectionVideoElementAutopopOutputModel, SectionVideoElementAutopopOutputEntry
from template_json_builder.ipsum_lorem_agents.default_content_provider.generator_utils import media_builder


# ------------------ Autopop functions ------------------
def _init_run_rng(variation_config: Optional[Dict], scope: str) -> Optional[random.Random]:
    """
    Initialize a run-scoped RNG based on global seed + profile + scope ('image'|'video').
    Returns None if variation is disabled.
    """
    if not (variation_config and variation_config.get("enabled")):
        return None
    profile = variation_config.get("profile", "light")
    base_seed = (variation_config.get("seed") or 0)
    # Mix in scope to have independent streams for image vs video
    mixed = ((base_seed) ^ hash((profile, scope))) & 0xFFFFFFFF
    return random.Random(mixed)


def _choose_dimensions_with_variation(
    rng: Optional[random.Random],
    variation_config: Optional[Dict],
    kind: str,  # "image" | "video"
    fallback_w: int,
    fallback_h: int,
) -> Tuple[int, int]:
    """
    Pick dimensions based on variation_config and profile using a run-scoped RNG.
    Falls back to provided meta width/height when disabled or no dims configured.
    """
    if not (variation_config and variation_config.get("enabled")):
        return fallback_w, fallback_h
    assert False, "Not implemented"


def _pick_slot(
    entry: SectionMediaElementAutopopInputEntry, 
    device_order: Tuple[Device, ...]
) -> Tuple[Device, MediaDeviceSpecificMetadata]:
    """
    Choose the first available device slot by preference order. If none found, raise.
    """
    for d in device_order:
        if d in entry.media_metadata:
            return d, entry.media_metadata[d]
    # fall back to any available
    if entry.media_metadata:
        d, meta = next(iter(entry.media_metadata.items()))
        return d, meta
    raise ValueError(f"No media_metadata provided for element {entry.element_id}")


def autopopulate_section_images(
    inp: SectionImageElementAutopopInputModel,
    *,
    device_preference: Tuple[Device, ...] = (Device.DESKTOP, Device.MOBILE),
    image_text_template: str = "{section_l0} {section_l1} image",
    variation_config: Optional[Dict] = None,
) -> SectionImageElementAutopopOutputModel:
    """
    For each image entry, pick a slot (device) by preference, build a placeholder image
    sized to that slot, and return SectionImageElementAutopopOutputModel.
    """
    mappings: List[SectionImageElementAutopopOutputEntry] = []
    # Initialize a run-scoped RNG so sampling varies across elements by sequence
    rng = _init_run_rng(variation_config, scope="image")
    for e in inp.images:
        chosen_device, meta = _pick_slot(e, device_preference)
        alt = image_text_template.format(section_l0=e.section_l0, section_l1=e.section_l1).strip()
        w, h = _choose_dimensions_with_variation(
            rng, variation_config, "image", meta.width, meta.height
        )
        img = media_builder.make_placeholder_image(
            w, h,
            alt=alt,
            text=f"{w}×{h}"
        )
        mappings.append(
            SectionImageElementAutopopOutputEntry(
                section_index=str(e.section_index),  # matches your dataclass type
                element_id=e.element_id,
                block_type=e.block_type,
                block_index=e.block_index,
                image=img,
            )
        )
    return SectionImageElementAutopopOutputModel(mappings=mappings)


def autopopulate_section_videos(
    inp: SectionVideoElementAutopopInputModel,
    *,
    device_preference: Tuple[Device, ...] = (Device.DESKTOP, Device.MOBILE),
    video_text_template: str = "{section_l0} {section_l1} video",
    variation_config: Optional[Dict] = None,
) -> SectionVideoElementAutopopOutputModel:
    mappings: List[SectionVideoElementAutopopOutputEntry] = []
    rng = _init_run_rng(variation_config, scope="video")
    for e in inp.videos:
        chosen_device, meta = _pick_slot(e, device_preference)
        base_alt = video_text_template.format(section_l0=e.section_l0, section_l1=e.section_l1).strip()
        w, h = _choose_dimensions_with_variation(
            rng, variation_config, "video", meta.width, meta.height
        )
        video, variant = media_builder.make_responsive_placeholder_video(
            w,
            h
        )
        # update alt after we know the variant
        video.alt = f"{base_alt} ({variant})"
        video.preview_image.alt = f"{base_alt} (preview)"
        mappings.append(
            SectionVideoElementAutopopOutputEntry(
                section_index=e.section_index,
                element_id=e.element_id,
                block_type=e.block_type,
                block_index=e.block_index,
                video=video,
            )
        )
    return SectionVideoElementAutopopOutputModel(mappings=mappings)
