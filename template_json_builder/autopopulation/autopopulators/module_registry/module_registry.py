"""
Module registry for the autopopulation pipeline.
Single source of truth for module configuration, execution order, and ownership.
"""

from typing import Dict, List, Optional, Type, Any
from template_json_builder.models.schema_and_code.element_level_properties import AutopopulationModuleTypes

# Import types from separate file to avoid circular imports
from .types import ModuleScope, RegistryProfile, ModuleRegistryEntry

# Import registry profile initializers
from .brand_pack_creation_registry import initialize_brand_pack_creation_registry
from .dummy_content_registry import initialize_dummy_content_registry
from .real_population_registry import initialize_real_population_registry
from .recreate_population_registry import initialize_recreate_population_registry
from .development_registry import initialize_development_registry


class ModuleRegistry:
    """
    Registry containing all module configurations.
    """
    
    def __init__(self, profile: RegistryProfile = RegistryProfile.REAL_POPULATION):
        self.profile = profile
        self.entries: Dict[AutopopulationModuleTypes, ModuleRegistryEntry] = {}
        self._initialize_registry_for_profile(profile)
    
    def _initialize_registry_for_profile(self, profile: RegistryProfile):
        """
        Initialize registry based on the specified profile.
        """
        if profile == RegistryProfile.BRAND_PACK_CREATION:
            initialize_brand_pack_creation_registry(self)
        elif profile == RegistryProfile.DUMMY_CONTENT:
            initialize_dummy_content_registry(self)
        elif profile == RegistryProfile.RECREATE_POPULATION:
            initialize_recreate_population_registry(self)
        elif profile == RegistryProfile.DEVELOPMENT:
            initialize_development_registry(self)
        else:  # REAL_POPULATION
            initialize_real_population_registry(self)
    
    def register(self, entry: ModuleRegistryEntry):
        """Register a module entry."""
        self.entries[entry.module] = entry
    
    def get_entry(self, module: AutopopulationModuleTypes) -> Optional[ModuleRegistryEntry]:
        """Get registry entry for a module."""
        return self.entries.get(module)
    
    def get_modules_by_scope(self, scope: ModuleScope) -> List[ModuleRegistryEntry]:
        """Get all modules for a given scope, sorted by priority."""
        modules = [entry for entry in self.entries.values() if entry.scope == scope]
        return modules
    
    def get_template_modules(self) -> List[ModuleRegistryEntry]:
        """Get template-scope modules in any order."""
        return self.get_modules_by_scope(ModuleScope.TEMPLATE)
    
    def get_section_modules(self) -> List[ModuleRegistryEntry]:
        """Get section-scope modules in any order."""
        return self.get_modules_by_scope(ModuleScope.SECTION)
    
    def get_element_modules(self) -> List[ModuleRegistryEntry]:
        """Get element-scope modules in any order."""
        return self.get_modules_by_scope(ModuleScope.ELEMENT)

    def get_profile(self) -> RegistryProfile:
        """Get the current registry profile."""
        return self.profile