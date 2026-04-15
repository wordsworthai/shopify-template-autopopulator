"""
Utility functions for extracting specific values from SectionAndBlockSettings.
"""

from typing import Any, Optional, Dict
from template_json_builder.models.autopop_dataclasses.section_autopopulation import SectionAndBlockSettings
import re
import html
from typing import Iterable


def _extract_desktop_value_from_dict(
    values_dict: Dict[str, Any], 
    context_name: str
) -> Optional[Any]:
    """
    Extract a desktop-specific value from a dictionary.
    
    Handles the common pattern of extracting values that can be either:
    1. Single value
    2. Desktop/mobile pair (prioritizes desktop)
    
    Args:
        values_dict: Dictionary to extract value from
        context_name: Name for error messages (e.g., "section setting", "block setting")
        
    Returns:
        The extracted value, or None if not found
        
    Raises:
        AssertionError: If more than 2 keys are found (unexpected structure)
    """
    if not values_dict:
        return None
        
    keys = list(values_dict.keys())
    if len(keys) == 1:
        return values_dict[keys[0]]
    elif len(keys) == 2:
        # Prioritize desktop if available
        if keys[0].endswith('desktop'):     
            return values_dict[keys[0]]
        else:
            return values_dict[keys[1]]
    else:
        assert False, f"Unexpected number of {context_name} keys: {len(keys)}"


def extract_desktop_value_from_settings(settings: SectionAndBlockSettings) -> Optional[Any]:
    """
    Extract a desktop-specific value from SectionAndBlockSettings.
    
    This function handles the common pattern of extracting values that can be either:
    1. In section_settings (single value or desktop/mobile pair)
    2. In template_block_settings (single value or desktop/mobile pair)
    
    For desktop/mobile pairs, it prioritizes desktop values.
    
    Args:
        settings: SectionAndBlockSettings to extract value from
        
    Returns:
        The extracted value, or None if not found
        
    Raises:
        AssertionError: If more than 2 keys are found (unexpected structure)
    """
    # First try section settings
    if settings.section_settings:
        return _extract_desktop_value_from_dict(settings.section_settings, "section setting")
    
    # Then try template block settings - find max value across all blocks
    elif settings.template_block_settings:
        max_value = None
        for block_setting in settings.template_block_settings:
            block_value = _extract_desktop_value_from_dict(block_setting.values, "block setting")
            if block_value is not None:
                if max_value is None or block_value > max_value:
                    max_value = block_value
        return max_value
    
    return None


def extract_font_size_from_settings(settings: SectionAndBlockSettings) -> int:
    """
    Extract font size from SectionAndBlockSettings.
    
    Args:
        settings: SectionAndBlockSettings containing font size information
        
    Returns:
        Font size value, or -1 if not found
    """
    font_size = extract_desktop_value_from_settings(settings)
    return font_size if font_size is not None else -1


_TAG_RE = re.compile(r"<[^>]+>")

def _strip_html(s: str) -> str:
    """Remove HTML tags, unescape entities, collapse whitespace."""
    # remove tags
    s = _TAG_RE.sub("", s)
    # unescape entities (&amp; → &)
    s = html.unescape(s)
    # collapse whitespace
    s = re.sub(r"\s+", " ", s).strip()
    return s


def extract_max_character_length_from_settings(settings: SectionAndBlockSettings) -> int:
    """
    Extract the maximum character length from string values in SectionAndBlockSettings.
    HTML tags are stripped before computing length (e.g., "<p>3709 Reviews</p>" -> "3709 Reviews").
    """
    max_length = 0

    # section_settings (dict of key -> value)
    if getattr(settings, "section_settings", None):
        for value in settings.section_settings.values():
            if isinstance(value, str):
                clean = _strip_html(value)
                max_length = max(max_length, len(clean))

    # template_block_settings (list of objects each with .values: dict)
    if getattr(settings, "template_block_settings", None):
        for block_setting in settings.template_block_settings or []:
            values = getattr(block_setting, "values", {}) or {}
            for value in values.values():
                if isinstance(value, str):
                    clean = _strip_html(value)
                    max_length = max(max_length, len(clean))

    return max_length


def _word_count(s: str) -> int:
    """Count words after trimming; treats any whitespace-separated token as a word."""
    s = s.strip()
    if not s:
        return 0
    return len(re.split(r"\s+", s))


def extract_max_word_count_from_settings(settings: SectionAndBlockSettings) -> int:
    """
    Extract the maximum word count from string values in SectionAndBlockSettings.
    HTML tags are stripped before counting (e.g., "<p>3709 Reviews</p>" -> "3709 Reviews" -> 2).
    """
    max_words = 0

    # section_settings (dict of key -> value)
    if getattr(settings, "section_settings", None):
        for value in settings.section_settings.values():
            if isinstance(value, str):
                clean = _strip_html(value)
                max_words = max(max_words, _word_count(clean))
            elif isinstance(value, (list, tuple)):
                for item in value:
                    if isinstance(item, str):
                        clean = _strip_html(item)
                        max_words = max(max_words, _word_count(clean))

    # template_block_settings (list of objects each with .values: dict)
    if getattr(settings, "template_block_settings", None):
        for block_setting in settings.template_block_settings or []:
            values = getattr(block_setting, "values", {}) or {}
            for value in values.values():
                if isinstance(value, str):
                    clean = _strip_html(value)
                    max_words = max(max_words, _word_count(clean))
                elif isinstance(value, (list, tuple)):
                    for item in value:
                        if isinstance(item, str):
                            clean = _strip_html(item)
                            max_words = max(max_words, _word_count(clean))

    return max_words
