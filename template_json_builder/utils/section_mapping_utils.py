"""
Utilities for section ID mapping.
"""
import secrets
from typing import Dict, List, Tuple


def build_template_unique_section_id_map(section_id_list: List[str]) -> Dict[str, str]:
    """
    Build mapping from section_id_index to unique schema section ID.

    Args:
        section_id_list: Original section IDs in template order (can contain duplicates).

    Returns:
        Dict mapping "section_id_index" -> "section_id_random_suffix".
    """
    return {
        f"{section_id}_{index}": f"{section_id}_{secrets.token_hex(8)}"
        for index, section_id in enumerate(section_id_list)
    }


def build_schema_section_ids_and_section_ids(
    enabled_section_ids: List[str],
    section_id_list: List[str],
) -> List[Tuple[str, str]]:
    """
    Build (schema_section_id, original_section_id) pairs in template order.

    Args:
        enabled_section_ids: Schema section IDs (template IDs) in template order.
        section_id_list: Original section IDs in template order.

    Returns:
        List of (schema_section_id, original_section_id) tuples.
    """
    return list(zip(enabled_section_ids, section_id_list))
