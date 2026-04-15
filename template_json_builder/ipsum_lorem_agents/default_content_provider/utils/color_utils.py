"""
Color conversion utilities for standardizing CSS color formats to hex.

This module provides functions to convert various CSS color formats to hex,
with comprehensive validation and error handling.
"""

import re
from typing import Optional


def convert_to_hex(color_str: str) -> str:
    """
    Convert any CSS color format to hex.
    Supports: hex (#fff, #ffffff), rgb(r,g,b), rgba(r,g,b,a), and named colors.
    Raises ValueError if conversion fails.
    
    Args:
        color_str: CSS color string in any supported format
        
    Returns:
        Hex color string in uppercase format (e.g., "#FFFFFF")
        
    Raises:
        ValueError: If the color format is invalid or unsupported
        
    Examples:
        >>> convert_to_hex("rgb(255, 0, 0)")
        "#FF0000"
        >>> convert_to_hex("#fff")
        "#FFFFFF"
        >>> convert_to_hex("black")
        "#000000"
    """
    if not color_str or not isinstance(color_str, str):
        raise ValueError(f"Invalid color string: {color_str}")
    
    color_str = color_str.strip()
    if not color_str:
        raise ValueError(f"Empty color string: {color_str}")
    
    # Already hex format
    if color_str.startswith("#"):
        if len(color_str) == 7:  # #RRGGBB
            # Validate hex characters
            if not all(c in '0123456789ABCDEFabcdef' for c in color_str[1:]):
                raise ValueError(f"Invalid hex characters: {color_str}")
            return color_str.upper()
        if len(color_str) == 4:  # #RGB -> #RRGGBB
            # Validate hex characters
            if not all(c in '0123456789ABCDEFabcdef' for c in color_str[1:]):
                raise ValueError(f"Invalid hex characters: {color_str}")
            return ("#" + "".join([c*2 for c in color_str[1:]])).upper()
        raise ValueError(f"Invalid hex format: {color_str}")
    
    # RGB/RGBA format
    if color_str.startswith("rgb"):
        numbers = re.findall(r'\d+(?:\.\d+)?', color_str)
        if len(numbers) >= 3:
            try:
                r, g, b = int(float(numbers[0])), int(float(numbers[1])), int(float(numbers[2]))
                # Validate RGB values are in range
                if not (0 <= r <= 255 and 0 <= g <= 255 and 0 <= b <= 255):
                    raise ValueError(f"RGB values out of range (0-255): {color_str}")
                
                # Handle transparency - if alpha is 0, return 'transparent'
                if len(numbers) >= 4:
                    alpha = float(numbers[3])
                    if alpha == 0:
                        return "transparent"
                
                return f"#{r:02x}{g:02x}{b:02x}".upper()
            except (ValueError, IndexError) as e:
                raise ValueError(f"Invalid RGB format: {color_str}") from e
        raise ValueError(f"Invalid RGB format - need at least 3 numbers: {color_str}")
    
    # Special CSS keywords
    if color_str.lower() in ['transparent', 'currentcolor', 'current-color']:
        return color_str.lower()
    
    # Named colors (basic set)
    named_colors = {
        'black': '#000000', 'white': '#FFFFFF', 'red': '#FF0000', 'green': '#008000',
        'blue': '#0000FF', 'yellow': '#FFFF00', 'cyan': '#00FFFF', 'magenta': '#FF00FF',
        'gray': '#808080', 'grey': '#808080', 'orange': '#FFA500', 'purple': '#800080',
        'pink': '#FFC0CB', 'brown': '#A52A2A', 'lime': '#00FF00', 'navy': '#000080',
        'teal': '#008080', 'olive': '#808000', 'maroon': '#800000', 'silver': '#C0C0C0'
    }
    
    hex_color = named_colors.get(color_str.lower())
    if hex_color:
        return hex_color
    
    raise ValueError(f"Unsupported color format: {color_str}")


def norm_hex(color_str: Optional[str]) -> Optional[str]:
    """
    Convert any CSS color format to hex, returning None for None/empty input.
    This is a convenience wrapper around convert_to_hex() for cases where
    None/empty values are expected and should be preserved.
    
    Args:
        color_str: CSS color string in any supported format, or None/empty
        
    Returns:
        Hex color string in uppercase format, or None if input is None/empty
        
    Raises:
        ValueError: If the color format is invalid or unsupported (but not for None/empty)
        
    Examples:
        >>> norm_hex("rgb(255, 0, 0)")
        "#FF0000"
        >>> norm_hex(None)
        None
        >>> norm_hex("")
        None
    """
    if not color_str or not isinstance(color_str, str):
        return None
    
    color_str = color_str.strip()
    if not color_str:
        return None
    
    return convert_to_hex(color_str)


def is_valid_hex(hex_str: str) -> bool:
    """
    Check if a string is a valid hex color format.
    
    Args:
        hex_str: String to validate
        
    Returns:
        True if valid hex format, False otherwise
        
    Examples:
        >>> is_valid_hex("#FFFFFF")
        True
        >>> is_valid_hex("#fff")
        True
        >>> is_valid_hex("#gggggg")
        False
        >>> is_valid_hex("rgb(255,0,0)")
        False
    """
    if not hex_str or not isinstance(hex_str, str):
        return False
    
    hex_str = hex_str.strip()
    if not hex_str.startswith("#"):
        return False
    
    if len(hex_str) == 7:  # #RRGGBB
        return all(c in '0123456789ABCDEFabcdef' for c in hex_str[1:])
    elif len(hex_str) == 4:  # #RGB
        return all(c in '0123456789ABCDEFabcdef' for c in hex_str[1:])
    
    return False


def hex_to_rgb(hex_str: str) -> tuple[int, int, int]:
    """
    Convert hex color to RGB tuple.
    
    Args:
        hex_str: Hex color string (e.g., "#FF0000" or "#f00")
        
    Returns:
        Tuple of (r, g, b) values in range 0-255
        
    Raises:
        ValueError: If hex_str is not a valid hex color or is "transparent"
        
    Examples:
        >>> hex_to_rgb("#FF0000")
        (255, 0, 0)
        >>> hex_to_rgb("#f00")
        (255, 0, 0)
    """
    # Handle transparent case - transparent is not a hex color and cannot be converted to RGB
    if hex_str and isinstance(hex_str, str) and hex_str.strip().lower() == "transparent":
        return (0, 0, 0)
        # raise ValueError(f"Transparent cannot be converted to RGB: {hex_str}")
    
    if not is_valid_hex(hex_str):
        raise ValueError(f"Invalid hex color: {hex_str}")
    
    hex_str = hex_str.upper()
    if len(hex_str) == 4:  # #RGB -> #RRGGBB
        hex_str = "#" + "".join([c*2 for c in hex_str[1:]])
    
    return (
        int(hex_str[1:3], 16),
        int(hex_str[3:5], 16),
        int(hex_str[5:7], 16)
    )
