from typing import List, Dict
from collections import defaultdict

def compare_settings_lists(
    a: List[Dict],
    b: List[Dict],
    block_type: str
) -> List[Dict]:
    assert block_type , "Block type should be defined"

    def normalize(settings):
        return {s["id"]: s["type"] for s in settings if "id" in s and "type" in s}

    a_map = normalize(a)
    b_map = normalize(b)

    diffs = []

    def annotate(diff: Dict) -> Dict:
        diff["block_type"] = block_type
        return diff

    for _id in a_map:
        if _id not in b_map:
            diffs.append(annotate({
                "change_type": "removed",
                "id": _id,
                "field": None,
                "before": {"id": _id, "type": a_map[_id]},
                "after": None
            }))
        elif a_map[_id] != b_map[_id]:
            diffs.append(annotate({
                "change_type": "modified",
                "id": _id,
                "field": "type",
                "before": a_map[_id],
                "after": b_map[_id]
            }))

    for _id in b_map:
        if _id not in a_map:
            diffs.append(annotate({
                "change_type": "added",
                "id": _id,
                "field": None,
                "before": None,
                "after": {"id": _id, "type": b_map[_id]}
            }))

    return diffs


def format_diffs_to_string(diffs) -> str:
    lines = []
    grouped = defaultdict(lambda: defaultdict(list))

    for diff in diffs:
        block_type = diff["block_type"]
        change_type = diff["change_type"]
        grouped[block_type][change_type].append(diff)

    change_order = ["modified", "added", "removed"]

    for block_type, changes in grouped.items():
        lines.append(f"\n🧱 Block Type: {block_type}\n")

        for change_type in change_order:
            if change_type not in changes:
                continue

            emoji = {
                "modified": "🔄 Modified",
                "added": "➕ Added",
                "removed": "➖ Removed"
            }[change_type]

            lines.append(f"  {emoji}:")

            for diff in changes[change_type]:
                _id = diff["id"]
                lines.append(f"    - ID: {_id}")
                if change_type == "modified":
                    lines.append(f"      • Field: {diff['field']}")
                    lines.append(f"      • Before: {diff['before']}")
                    lines.append(f"      • After: {diff['after']}")
                elif change_type == "added":
                    lines.append(f"      • Type: {diff['after']['type']}")
                elif change_type == "removed":
                    lines.append(f"      • Type: {diff['before']['type']}")
        
        lines.append("-" * 50)

    return "\n".join(lines)


def extract_developer_schema(dev_schema) -> Dict[str, List[Dict]]:
    section_schema = dev_schema["settings"]
    block_type_to_block_schema = {}
    for block in dev_schema.get("blocks", []):
        block_type_to_block_schema[block["type"]] = block.get("settings", [])
    return {
        "section_settings": section_schema,
        "block_type_to_settings": block_type_to_block_schema
    }


def compare_full_schema(boilerplate_schema, developer_schema_dict) -> List[Dict]:
    all_diffs = []

    # Compare section settings
    all_diffs += compare_settings_lists(
        a=boilerplate_schema["section_settings"],
        b=developer_schema_dict["section_settings"],
        block_type="wwai_base_settings"
    )

    # Compare block settings
    boilerplate_blocks = boilerplate_schema["block_type_to_settings"]
    developer_blocks = developer_schema_dict["block_type_to_settings"]
    all_block_types = set(boilerplate_blocks) | set(developer_blocks)

    for block_type in all_block_types:
        a_settings = boilerplate_blocks.get(block_type, [])
        b_settings = developer_blocks.get(block_type, [])

        all_diffs += compare_settings_lists(
            a=a_settings,
            b=b_settings,
            block_type=block_type
        )

    return all_diffs


def generate_schema_diff_summary(boilerplate_schema, dev_liquid_schema) -> str:
    dev_schema_structured = extract_developer_schema(dev_liquid_schema)
    boilerplate_schema_structured = extract_developer_schema(boilerplate_schema)
    diffs = compare_full_schema(dev_schema_structured, boilerplate_schema_structured)
    return format_diffs_to_string(diffs)