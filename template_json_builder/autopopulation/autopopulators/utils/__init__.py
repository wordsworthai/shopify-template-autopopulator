"""
Module populators for different autopopulation module types.
"""

from template_json_builder.autopopulation.autopopulators.utils.module_merger import ModuleMerger
from template_json_builder.autopopulation.autopopulators.utils.module_splitter import ModuleSplitter

__all__ = [
    "ModuleMerger",
    "ModuleSplitter"
]