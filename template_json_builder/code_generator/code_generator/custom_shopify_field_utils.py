from typing import Dict, Any, List, Tuple
from typing import Dict, Any, List, Tuple
from collections import defaultdict
from typing import Dict, Any, List, Tuple
from collections import defaultdict


SECTION_SENTINEL = "wwai_base_settings"

def _titleize(s: str) -> str:
    return s.replace("_", " ").strip().title()


def _coerce_default(shopify_type: str, default_value: Any, cfg: Dict[str, Any]) -> Any:
    if shopify_type == "range":
        if default_value is None or default_value == "":
            return cfg.get("min", 0)
        try:
            return int(default_value)
        except (ValueError, TypeError):
            try:
                return float(default_value)
            except (ValueError, TypeError):
                return cfg.get("min", 0)
    # select/text/color just pass through
    return default_value


def to_shopify_setting(field: Dict[str, Any]) -> Tuple[str, str, Dict[str, Any], Dict[str, Any]]:
    """
    Convert a single 'custom field' dict into a Shopify schema setting.
    Returns: (scope, block_type_or_None, shopify_setting, meta)
      scope: 'section' or 'block'
      block_type_or_None: block type if scope=='block' else ''
      shopify_setting: dict you can insert into schema.settings or the block's settings
      meta: non-schema metadata (e.g., connected_element_id, section_liquid_name)
    """
    # ---- Scope mapping
    block_type = field.get("block_type")
    if block_type == SECTION_SENTINEL or not block_type:
        scope, block_key = "section", ""
    else:
        scope, block_key = "block", block_type

    shopify_type = field["shopify_type"]
    setting_id = field["setting_id"]
    label = field.get("label") or _titleize(setting_id)

    # Pull config helpers
    range_cfg = field.get("range_config", {}) if shopify_type == "range" else {}
    select_cfg = field.get("select_config", {}) if shopify_type == "select" else {}

    # Coerce default
    default_value = _coerce_default(shopify_type, field.get("default_value"), range_cfg)

    # ---- Build base
    out: Dict[str, Any] = {"type": shopify_type, "id": setting_id, "label": label}

    # ---- Type-specific augmentation & validation
    if shopify_type == "range":
        for k in ("min", "max", "step"):
            if k not in range_cfg:
                raise ValueError(f"range_config.{k} missing for setting '{setting_id}'")
        out.update({"min": range_cfg["min"], "max": range_cfg["max"], "step": range_cfg["step"]})
        out["default"] = default_value

    elif shopify_type == "select":
        options = select_cfg.get("options", [])
        if not options:
            raise ValueError(f"select_config.options missing/non-empty for '{setting_id}'")
        # Validate default ∈ options
        values = {opt["value"] for opt in options if "value" in opt}
        if default_value not in values:
            # if absent, pick first option
            default_value = options[0]["value"]
        # Normalize labels if missing
        norm_options = [{"value": o["value"], "label": o.get("label") or _titleize(o["value"])} for o in options]
        out.update({"options": norm_options, "default": default_value})

    elif shopify_type in ("text", "color", "color_background", "checkbox", "radio", "textarea", "url", "number", "html", "richtext"):
        # Shopify allows many; we pass default if present
        if default_value not in (None, ""):
            out["default"] = default_value

    else:
        raise ValueError(f"Unsupported shopify_type '{shopify_type}' for '{setting_id}'")

    # ---- Meta (things we don't emit into schema)
    meta_keys = {"section_liquid_name", "connected_element_id", "block_type"}
    meta = {k: field.get(k) for k in meta_keys if k in field}

    return scope, block_key, out, meta


def _bucket(scope: str, block_key: str) -> Tuple[str, str]:
    return (scope, block_key or "")


def _elem_block_key(elem_id: str | None, block_key: str) -> tuple[str, str]:
    """Return a tuple key (element_id, block_type)."""
    assert elem_id != None and elem_id != "", "Element id is None or empty"
    return (elem_id, block_key or SECTION_SENTINEL)


def validate_and_group(custom_fields: List[Dict[str, Any]]):
    """
    Group by (connected_element_id, block_type) with flat lists:
      by_element[ "<elem_id>:::<block_type>" ] = {
        "element_id": <elem_id or "">,
        "block_type": <block_type or "">,
        "section": [ ...section-scope settings... ],
        "blocks":  [ ...block-scope settings for that block_type... ],
      }

    Also returns 'without_element' for fields lacking connected_element_id:
      without_element = {
        "section": [ ... ],
        "blocks_by_type": { "<block_type>": [ ... ] }
      }

    Raises ValueError for any duplicate (scope, block_type, id).
    """
    by_element: Dict[str, Dict[str, Any]] = {}
    without_element = {"section": [], "blocks_by_type": defaultdict(list)}

    # seen[(scope, block_key)][id] -> {"index": int, "type": str}
    seen: Dict[Tuple[str, str], Dict[str, Dict[str, Any]]] = {}

    for idx, field in enumerate(custom_fields):
        scope, block_key, setting, meta = to_shopify_setting(field)  # your existing helper
        setting_id = setting["id"]
        setting_type = setting.get("type", "unknown")
        bkt = _bucket(scope, block_key)

        if bkt not in seen:
            seen[bkt] = {}
        if setting_id in seen[bkt]:
            first = seen[bkt][setting_id]
            human_block = block_key or "section"
            raise ValueError(
                "Duplicate setting id detected.\n"
                f"- Scope: {scope}\n"
                f"- Block type: {human_block}\n"
                f"- Setting id: {setting_id}\n"
                f"- First occurrence: index {first['index']} (type='{first['type']}')\n"
                f"- Second occurrence: index {idx} (type='{setting_type}')\n"
                "Please rename one of the settings so ids are unique per (scope, block_type)."
            )
        seen[bkt][setting_id] = {"index": idx, "type": setting_type}

        elem_id = meta.get("connected_element_id")
        if elem_id:
            key = _elem_block_key(elem_id, block_key)
            if key not in by_element:
                by_element[key] = {
                    "section": [],
                    "blocks": []
                }
            if scope == "section":
                by_element[key]["section"].append(setting)
            else:
                # block-scoped; these all target the same block_type held in key
                by_element[key]["blocks"].append(setting)
        else:
            # no connected element → collect separately
            if scope == "section":
                without_element["section"].append(setting)
            else:
                without_element["blocks_by_type"][block_key].append(setting)

    # normalize defaultdicts
    without_element["blocks_by_type"] = dict(without_element["blocks_by_type"])

    return {
        "by_element": by_element,             # keyed by "<elem_id>:::<block_type>"
        "without_element": without_element    # blocks grouped by type
    }
