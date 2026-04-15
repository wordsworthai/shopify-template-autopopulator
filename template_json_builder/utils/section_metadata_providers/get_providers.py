from typing import Dict, Any, Optional, List, Any
from template_json_builder.autopopulation.autopopulators.graph_state import AutopopDataDependencies
from template_json_builder.utils.section_metadata_providers.brand_palette.provider import BrandStylesProvider
from template_json_builder.utils.section_metadata_providers.sections_metadata.provider import SectionMetadataProvider
from template_json_builder.utils.section_metadata_providers.image_metadata.providers import ImageDimensionsProvider
from template_json_builder.utils.section_metadata_providers.parent_elements.provider import AutoPopParentResolver
from template_json_builder.utils.section_metadata_providers.semantic_element_description.provider import SemanticElementDescriptionProvider

def get_providers_from_data_deps(data_dependencies: AutopopDataDependencies) -> Dict[str, Any]:
    """
    Get the providers for a brand.
    """
    # Init template level brand palette provider.
    if data_dependencies.brand_stylepack_data:
        brand_palette_provider = BrandStylesProvider(data_dependencies.brand_stylepack_data)
    else:
        brand_palette_provider = None
    
    
    # Init section metadata provider.
    section_metadata_provider = None
    if data_dependencies.section_metadata_data:
        section_metadata_provider = SectionMetadataProvider(data_dependencies.section_metadata_data)
    
    image_dimensions_metadata_provider = None
    if data_dependencies.image_dimensions_metadata_data:
        image_dimensions_metadata_provider = ImageDimensionsProvider(data_dependencies.image_dimensions_metadata_data)
    
    elements_parents_metadata_provider = None
    if data_dependencies.elements_parents_metadata_data:
        elements_parents_metadata_provider = AutoPopParentResolver(data_dependencies.elements_parents_metadata_data)
    
    semantic_name_description_provider = None
    if data_dependencies.semantic_name_description_data:
        semantic_name_description_provider = SemanticElementDescriptionProvider(data_dependencies.semantic_name_description_data)
        
    return {
        "brand_palette": brand_palette_provider,
        "image_dimensions_metadata": image_dimensions_metadata_provider,
        "sections_metadata": section_metadata_provider,
        "layout_parents_info_metadata": elements_parents_metadata_provider,
        "semantic_name_description": semantic_name_description_provider
    }