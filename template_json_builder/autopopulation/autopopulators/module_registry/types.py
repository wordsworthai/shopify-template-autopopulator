"""
Types and dataclasses for the module registry.
Separated to avoid circular import issues.
"""

from typing import Dict, List, Optional, Type, Any
from dataclasses import dataclass
from enum import Enum
from template_json_builder.models.schema_and_code.element_level_properties import AutopopulationModuleTypes


class ModuleScope(Enum):
    """Scope at which a module operates."""
    TEMPLATE = "template"
    SECTION = "section" 
    ELEMENT = "element"


class RegistryProfile(Enum):
    """Different registry profiles for different pipeline phases."""
    BRAND_PACK_CREATION = "brand_pack_creation"
    DUMMY_CONTENT = "dummy_content"
    REAL_POPULATION = "real_population"
    RECREATE_POPULATION = "recreate_population"
    DEVELOPMENT = "development"


@dataclass
class ModuleRegistryEntry:
    """
    Registry entry for a single module.
    """
    module: AutopopulationModuleTypes  # Module type
    scope: ModuleScope                 # Where it runs (template/section/element)
    populator_cls: Type               # Populator class to instantiate
    description: str = ""             # Human-readable description
