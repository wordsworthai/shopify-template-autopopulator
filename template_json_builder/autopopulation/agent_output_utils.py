from typing import Optional
from typing import Dict, Tuple

KeyT = Tuple[int, str, str]  # (section_index, background_container_element_id, background_container_block_type)


def group_background_container_color(container_color_agent_output):
    grouped_response = {}
    for element in container_color_agent_output['mappings']:
        key = (element['section_id'], element['element_id'], element['block_type'])
        assert key not in grouped_response, f"Key {key} already exists in grouped_response"
        grouped_response[key] = element['background_color_hex']
    return grouped_response

def group_button_color_types(buttons_agent_output: dict) -> Dict[KeyT, str]:
    """
    Build a dict:
      (section_index, background_container_element_id, background_container_block_type) -> button_color_type

    Assumes a serialized payload shaped like:
      {"buttons": [{"section_index": int, "background_container_element_id": str,
                    "background_container_block_type": str, "button_color_type": str}, ...]}
    Raises AssertionError on duplicate keys.
    """
    if not isinstance(buttons_agent_output, dict) or "buttons" not in buttons_agent_output:
        raise ValueError("Expected dict with key 'buttons'")

    grouped: Dict[KeyT, str] = {}
    for b in buttons_agent_output["buttons"]:
        sec_idx  = int(b["section_index"])
        el_id    = str(b["background_container_element_id"])
        blk_type = str(b["background_container_block_type"])
        color    = str(b["button_color_type"])  # already enum value string after serialization

        key = (sec_idx, el_id, blk_type)
        assert key not in grouped, f"Duplicate key {key} in grouped result"
        grouped[key] = color

    return grouped


def group_text_color_types(texts_agent_output: dict) -> Dict[KeyT, str]:
    """
    Build a dict:
      (section_index, background_container_element_id, background_container_block_type) -> text_color_type

    Assumes a serialized payload shaped like:
      {"texts": [{"section_index": int, "background_container_element_id": str,
                  "background_container_block_type": str, "text_color_type": str}, ...]}
    Raises:
      - ValueError if payload is malformed
      - AssertionError on duplicate keys
    """
    if not isinstance(texts_agent_output, dict) or "texts" not in texts_agent_output:
        raise ValueError("Expected dict with key 'texts'")

    grouped: Dict[KeyT, str] = {}
    for t in texts_agent_output["texts"]:
        sec_idx  = int(t["section_index"])
        el_id    = str(t["background_container_element_id"])
        blk_type = str(t["background_container_block_type"])
        color    = str(t["text_color_type"])  # already enum value string after serialization

        key = (sec_idx, el_id, blk_type)
        assert key not in grouped, f"Duplicate key {key} in grouped result"
        grouped[key] = color

    return grouped


def group_input_color_types(inputs_agent_output: dict) -> Dict[KeyT, str]:
    """
    Build a dict:
      (section_index, background_container_element_id, background_container_block_type) -> text_color_type

    Assumes a serialized payload shaped like:
      {"inputs": [{"section_index": int, "background_container_element_id": str,
                  "background_container_block_type": str, "text_color_type": str}, ...]}
    Same structure as text color output.
    """
    if not isinstance(inputs_agent_output, dict) or "inputs" not in inputs_agent_output:
        raise ValueError("Expected dict with key 'inputs'")

    grouped: Dict[KeyT, str] = {}
    for t in inputs_agent_output["inputs"]:
        sec_idx = int(t["section_index"])
        el_id = str(t["background_container_element_id"])
        blk_type = str(t["background_container_block_type"])
        color = str(t["text_color_type"])

        key = (sec_idx, el_id, blk_type)
        assert key not in grouped, f"Duplicate key {key} in grouped result"
        grouped[key] = color

    return grouped


def group_misc_color_types(misc_agent_output: dict) -> Dict[KeyT, Dict[str, str]]:
    """
    Build a dict:
      (section_index, background_container_element_id, background_container_block_type)
        -> {"star": <star_color_type>, "icon": <icon_color_type>, "border": <media_border_color_type>}

    Assumes payload:
      {"misc_elements": [{"section_index": int, "background_container_element_id": str,
                          "background_container_block_type": str,
                          "star_color_type": str, "icon_color_type": str,
                          "media_border_color_type": str}, ...]}
    """
    if not isinstance(misc_agent_output, dict) or "misc_elements" not in misc_agent_output:
        raise ValueError("Expected dict with key 'misc_elements'")

    grouped: Dict[KeyT, Dict[str, str]] = {}
    for e in misc_agent_output["misc_elements"]:
        sec_idx  = int(e["section_index"])
        el_id    = str(e["background_container_element_id"])
        blk_type = str(e["background_container_block_type"])
        star     = str(e["star_color_type"])
        icon     = str(e["icon_color_type"])
        border   = str(e["media_border_color_type"])

        key = (sec_idx, el_id, blk_type)
        assert key not in grouped, f"Duplicate key {key} in grouped result"
        grouped[key] = {"star": star, "icon": icon, "border": border}

    return grouped

from enum import Enum
from typing import Any, Mapping, Tuple, Type, TypeVar

E = TypeVar("E", bound=Enum)

def _match_mapping_key_case_insensitive(k: str, mapping: Mapping[str, Any]) -> Optional[str]:
    """Return the actual mapping key that equals k (case-insensitive), else None."""
    if k in mapping:
        return k
    k_lower = k.lower()
    for mk in mapping.keys():
        if mk.lower() == k_lower:
            return mk
    return None

def resolve_map_by_enum_or_value(
    candidate: Any,
    mapping: Mapping[str, Any],
    enum_cls: Type[E],
    aliases: Optional[Mapping[str, str]] = None,
) -> Tuple[str, Any]:
    """
    Returns (normalized_key, mapped_value).

    Accepts:
      - enum member: AuxColorRole.SPECIAL_2
      - enum name (any case): "SPECIAL_2"
      - dotted enum name: "AuxColorRole.SPECIAL_2"
      - enum value: "special_element_color_2"
      - direct mapping key (case-insensitive)

    If the resolved enum value isn't in `mapping`, tries `aliases` (e.g.,
    {"special_element_color_2": "special_element_color_1"}). Case-insensitive match for mapping keys.
    """
    # 1) enum member directly
    if isinstance(candidate, enum_cls):
        resolved_value = candidate.value
    # 2) string forms
    elif isinstance(candidate, str):
        s = candidate.strip()

        # direct mapping key (ci)
        actual = _match_mapping_key_case_insensitive(s, mapping)
        if actual is not None:
            return actual, mapping[actual]

        # dotted or plain enum name -> enum value
        tail = s.split(".")[-1] if "." in s else s
        name_upper = tail.upper().replace(" ", "_")

        if name_upper in enum_cls.__members__:  # by name
            resolved_value = enum_cls[name_upper].value
        else:
            # try as enum value (exact)
            try:
                resolved_value = enum_cls(s).value
            except ValueError:
                raise KeyError(
                    f"{candidate!r} is neither a valid key nor resolvable to {enum_cls.__name__}. "
                    f"Valid keys: {list(mapping.keys())}, enum names: {list(enum_cls.__members__.keys())}"
                )
    else:
        raise TypeError(f"Expected {enum_cls.__name__} or str, got {type(candidate)}")

    # Now we have a resolved enum VALUE; look it up in mapping (ci)
    actual = _match_mapping_key_case_insensitive(resolved_value, mapping)
    if actual is not None:
        return actual, mapping[actual]

    # Try aliases if provided (e.g., SPECIAL_2 -> SPECIAL_1)
    if aliases:
        alias_value = aliases.get(resolved_value)
        if alias_value is not None:
            actual_alias = _match_mapping_key_case_insensitive(alias_value, mapping)
            if actual_alias is not None:
                return actual_alias, mapping[actual_alias]

    # Clear error when value resolved but not present in mapping
    raise KeyError(
        f"Resolved enum value '{resolved_value}' not found in mapping keys {list(mapping.keys())}."
        + (f" Tried alias '{aliases.get(resolved_value)}'." if aliases and resolved_value in aliases else "")
    )

def group_text_semantic_names(texts_semantic_name_output: dict) -> Dict[KeyT, str]:
    """
    Build a dict:
      (section_index, background_container_element_id, background_container_block_type) -> text_color_type

    Assumes a serialized payload shaped like:
      {"texts": [{"section_index": int, "background_container_element_id": str,
                  "background_container_block_type": str, "text_color_type": str}, ...]}
    Raises:
      - ValueError if payload is malformed
      - AssertionError on duplicate keys
    """
    if not isinstance(texts_semantic_name_output, dict) or "mappings" not in texts_semantic_name_output:
        raise ValueError("Expected dict with key 'mappings'")

    grouped: Dict[KeyT, str] = {}
    for t in texts_semantic_name_output["mappings"]:
        sec_id  = str(t["section_id"])
        el_id    = str(t["element_id"])
        blk_type = str(t["block_type"])
        semantic_name    = str(t["semantic_name"])  # already enum value string after serialization

        key = (sec_id, el_id, blk_type)
        assert key not in grouped, f"Duplicate key {key} in grouped result"
        grouped[key] = semantic_name

    return grouped


from enum import Enum
from typing import Any, Type, TypeVar

E = TypeVar("E", bound=Enum)

def resolve_enum_value(candidate: Any, enum_cls: Type[E]) -> str:
    """
    Normalize `candidate` to the enum VALUE (e.g., "subheading").
    Accepts:
      - enum member: TextRole.SUBHEADING
      - dotted enum name: "TextRole.SUBHEADING"
      - enum name (any case): "SUBHEADING"
      - enum value (any case): "subheading" or "SubHeading" (case-insensitive match)

    Raises KeyError on failure with a helpful message.
    """
    # 1) Already an enum member
    if isinstance(candidate, enum_cls):
        return candidate.value

    # 2) String forms
    if isinstance(candidate, str):
        s = candidate.strip()

        # (a) exact enum value (fast path)
        try:
            return enum_cls(s).value  # works if s is exactly an enum VALUE
        except ValueError:
            pass

        # (b) dotted name like "TextRole.SUBHEADING" -> "SUBHEADING"
        tail = s.split(".")[-1] if "." in s else s
        name_upper = tail.upper().replace(" ", "_")

        # try by NAME
        if name_upper in enum_cls.__members__:
            return enum_cls[name_upper].value

        # (c) case-insensitive value match (e.g., "SubHeading" -> "subheading")
        s_lower = s.lower()
        for member in enum_cls:  # type: ignore[assignment]
            if str(member.value).lower() == s_lower:
                return member.value

        raise KeyError(
            f"{candidate!r} is not a valid {enum_cls.__name__} name/value. "
            f"Names: {list(enum_cls.__members__.keys())}; "
            f"Values: {[m.value for m in enum_cls]}"
        )

    # 3) Unsupported type
    raise TypeError(f"Expected {enum_cls.__name__} or str, got {type(candidate)}")


from typing import Dict, Tuple

KeyTextT = Tuple[str, str, int]  # (element_id, block_type, block_index)

def group_text_content(text_content_output: dict) -> Dict[KeyTextT, str]:
    """
    Build a dict:
      (element_id, block_type, block_index) -> text

    Assumes a serialized payload shaped like:
      {"mappings": [{"element_id": str, "block_type": str, "block_index": int, "text": str}, ...]}
    Raises:
      - ValueError if payload is malformed
      - AssertionError on duplicate keys
    """
    if not isinstance(text_content_output, dict) or "mappings" not in text_content_output:
        raise ValueError("Expected dict with key 'mappings'")

    grouped: Dict[KeyTextT, str] = {}
    for m in text_content_output["mappings"]:
        el_id     = str(m["element_id"])
        blk_type  = str(m["block_type"])
        blk_index = int(m["block_index"])
        text      = str(m.get("text", ""))

        key = (el_id, blk_type, blk_index)
        assert key not in grouped, f"Duplicate key {key} in grouped result"
        grouped[key] = text

    return grouped


def group_html_content(html_content_output: dict) -> Dict[KeyTextT, str]:
    """
    Build a dict:
      (element_id, block_type, block_index) -> embed_html string

    Assumes a serialized payload shaped like:
      {"mappings": [{"element_id": str, "block_type": str, "block_index": int, "embed_html": str}, ...]}
    Raises:
      - ValueError if payload is malformed
      - AssertionError on duplicate keys
    """
    if not isinstance(html_content_output, dict) or "mappings" not in html_content_output:
        raise ValueError("Expected dict with key 'mappings'")

    grouped: Dict[KeyTextT, str] = {}
    for m in html_content_output["mappings"]:
        el_id = str(m["element_id"])
        blk_type = str(m["block_type"])
        blk_index = int(m["block_index"])
        embed_html = str(m.get("embed_html", m.get("html", "")))

        key = (el_id, blk_type, blk_index)
        assert key not in grouped, f"Duplicate key {key} in grouped result"
        grouped[key] = embed_html

    return grouped


from typing import Dict, Tuple

KeyVideoT = Tuple[str, str, int]  # (element_id, block_type, block_index)

def group_video_content(video_output: dict) -> Dict[KeyVideoT, dict]:
    """
    Build a dict:
      (element_id, block_type, block_index) -> video (dict)

    Assumes a serialized payload shaped like:
      {"mappings": [{"element_id": str, "block_type": str, "block_index": int, "video": dict, ...}, ...]}
    Ignores other fields (e.g., section_index).
    Raises:
      - ValueError if payload is malformed
      - AssertionError on duplicate keys
    """
    if not isinstance(video_output, dict) or "mappings" not in video_output:
        raise ValueError("Expected dict with key 'mappings'")

    grouped: Dict[KeyVideoT, dict] = {}
    for m in video_output["mappings"]:
        el_id     = str(m["element_id"])
        blk_type  = str(m["block_type"])
        blk_index = int(m["block_index"])
        video     = m.get("video")
        if not isinstance(video, dict):
            raise ValueError(f"Entry for {(el_id, blk_type, blk_index)} missing serialized 'video' dict")

        key = (el_id, blk_type, blk_index)
        assert key not in grouped, f"Duplicate key {key} in grouped result"
        grouped[key] = video

    return grouped

from typing import Dict, Tuple

KeyImageT = Tuple[str, str, int]  # (element_id, block_type, block_index)

def group_image_content(image_output: dict) -> Dict[KeyImageT, dict]:
    """
    Build a dict:
      (element_id, block_type, block_index) -> image (dict)

    Assumes a serialized payload shaped like:
      {"mappings": [{"element_id": str, "block_type": str, "block_index": int, "image": dict, ...}, ...]}
    Ignores other fields (e.g., section_index).
    Raises:
      - ValueError if payload is malformed
      - AssertionError on duplicate keys
    """
    if not isinstance(image_output, dict) or "mappings" not in image_output:
        raise ValueError("Expected dict with key 'mappings'")

    grouped: Dict[KeyImageT, dict] = {}
    for m in image_output["mappings"]:
        el_id     = str(m["element_id"])
        blk_type  = str(m["block_type"])
        blk_index = int(m["block_index"])
        image     = m.get("image")
        if not isinstance(image, dict):
            raise ValueError(f"Entry for {(el_id, blk_type, blk_index)} missing serialized 'image' dict")

        key = (el_id, blk_type, blk_index)
        assert key not in grouped, f"Duplicate key {key} in grouped result"
        grouped[key] = image

    return grouped

from typing import Dict, Tuple

KeyProductT = Tuple[str, str, int]  # (element_id, block_type, block_index)

def group_product_content(product_output: dict) -> Dict[KeyProductT, dict]:
    """
    Build a dict:
      (element_id, block_type, block_index) -> product_json (dict)

    Assumes a serialized payload shaped like:
      {"mappings": [{"element_id": str, "block_type": str, "block_index": int, "product_json": dict, ...}, ...]}
    Ignores other fields (e.g., section_index).
    Raises:
      - ValueError if payload is malformed
      - AssertionError on duplicate keys
    """
    if not isinstance(product_output, dict) or "mappings" not in product_output:
        raise ValueError("Expected dict with key 'mappings'")

    grouped: Dict[KeyProductT, dict] = {}
    for m in product_output["mappings"]:
        el_id      = str(m["element_id"])
        blk_type   = str(m["block_type"])
        blk_index  = int(m["block_index"])
        product_js = m.get("product_json")
        if not isinstance(product_js, dict):
            raise ValueError(f"Entry for {(el_id, blk_type, blk_index)} missing serialized 'product_json' dict")

        key = (el_id, blk_type, blk_index)
        assert key not in grouped, f"Duplicate key {key} in grouped result"
        grouped[key] = product_js

    return grouped
