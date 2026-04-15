"""
Utility to convert media dimensions data to media_metadata format.
"""
from template_json_builder.models.autopop_dataclasses.prompt_spec.prompt_dataclasses_media import Device, MediaDeviceSpecificMetadata
from typing import Dict, Optional, Any

def convert_media_dims_to_metadata(media_dims: Dict[str, Any]) -> Optional[Dict[Device, MediaDeviceSpecificMetadata]]:
    """
    Convert media dimensions data to media_metadata format.
    
    Args:
        media_dims: Dictionary with device keys ('desktop', 'mobile') and dimension data or None
        
    Returns:
        Dictionary mapping Device enum to MediaDeviceSpecificMetadata, or None if no valid data
    """
    if not media_dims:
        return None
    
    media_metadata = {}
    
    # Convert desktop data
    if 'desktop' in media_dims and media_dims['desktop'] is not None:
        desktop_data = media_dims['desktop']
        if all(key in desktop_data for key in ['width', 'height', 'source']):
            media_metadata[Device.DESKTOP] = MediaDeviceSpecificMetadata(
                width=desktop_data['width'],
                height=desktop_data['height'],
                source=desktop_data['source']
            )
    
    # Convert mobile data
    if 'mobile' in media_dims and media_dims['mobile'] is not None:
        mobile_data = media_dims['mobile']
        if all(key in mobile_data for key in ['width', 'height', 'source']):
            media_metadata[Device.MOBILE] = MediaDeviceSpecificMetadata(
                width=mobile_data['width'],
                height=mobile_data['height'],
                source=mobile_data['source']
            )
    
    # Return None if no valid metadata was created
    return media_metadata if media_metadata else None


def create_media_metadata_from_dimensions(
    desktop_dims: Optional[Dict[str, Any]] = None,
    mobile_dims: Optional[Dict[str, Any]] = None
) -> Optional[Dict[Device, MediaDeviceSpecificMetadata]]:
    """
    Create media_metadata from separate desktop and mobile dimension dictionaries.
    
    Args:
        desktop_dims: Dictionary with 'width', 'height', 'source' keys for desktop
        mobile_dims: Dictionary with 'width', 'height', 'source' keys for mobile
        
    Returns:
        Dictionary mapping Device enum to MediaDeviceSpecificMetadata, or None if no valid data
    """
    media_metadata = {}
    
    # Add desktop metadata
    if desktop_dims and all(key in desktop_dims for key in ['width', 'height', 'source']):
        media_metadata[Device.DESKTOP] = MediaDeviceSpecificMetadata(
            width=desktop_dims['width'],
            height=desktop_dims['height'],
            source=desktop_dims['source']
        )
    
    # Add mobile metadata
    if mobile_dims and all(key in mobile_dims for key in ['width', 'height', 'source']):
        media_metadata[Device.MOBILE] = MediaDeviceSpecificMetadata(
            width=mobile_dims['width'],
            height=mobile_dims['height'],
            source=mobile_dims['source']
        )
    
    # Return None if no valid metadata was created
    return media_metadata if media_metadata else None