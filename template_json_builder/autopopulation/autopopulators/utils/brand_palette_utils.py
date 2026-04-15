"""
Utility functions for brand palette provider management.
"""
from typing import Dict, Any


def get_brand_palette_provider_for_section(providers: Dict[str, Any]):
    """
    Get the appropriate brand palette provider for a given section.
    Prioritizes section-wise brand palette if available, falls back to template-level.
    
    Args:
        providers: Dictionary of providers
        section_id: The section ID to get brand palette for (may have 'template--' prefix)
        
    Returns:
        Brand palette provider (either section-wise or template-level)
    """        
    # Fall back to template-level brand palette
    template_brand_provider = providers.get("brand_palette", None)    
    return template_brand_provider