"""
Module populators for different autopopulation module types.
"""

from template_json_builder.autopopulation.autopopulators.section_level_populators.section_level_populator import DefaultCopySectionPopulator, DefaultEmptySemanticNameSectionPopulator
from template_json_builder.autopopulation.autopopulators.section_level_populators.section_level_semantic_name_populator import DefaultSectionLevelSemanticNamePopulator
from template_json_builder.autopopulation.autopopulators.section_level_populators.section_elements_brand_style_pack_populator import SectionElementsBrandStylePackPopulator

__all__ = [
    "DefaultCopySectionPopulator",
    "DefaultSectionLevelSemanticNamePopulator",
    "SectionElementsBrandStylePackPopulator",
    "DefaultEmptySemanticNameSectionPopulator"
]