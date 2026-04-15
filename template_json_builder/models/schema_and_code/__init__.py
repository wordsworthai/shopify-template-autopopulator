"""
Schema and code generation models for sections and elements.
"""
from template_json_builder.models.schema_and_code.element_level_properties import (
    AutopopulationModuleTypes,
    ElementType,
    ElementPropertyInfo,
    ElementInfo,
    PropertyFieldType,
)
from template_json_builder.models.schema_and_code.section_schema_properties import (
    SectionData,
    SectionElementDef,
)
from template_json_builder.models.schema_and_code.shopify_section import Section
from template_json_builder.models.schema_and_code.generation.liquid_code_generation import ElementLevelLiquidCode
from template_json_builder.models.schema_and_code.generation.element_creation import ElementCreationResult
from template_json_builder.models.schema_and_code.generation.section_creation import SectionOutputData

__all__ = [
    "AutopopulationModuleTypes",
    "ElementType",
    "ElementPropertyInfo",
    "ElementInfo",
    "PropertyFieldType",
    "SectionData",
    "SectionElementDef",
    "Section",
    "ElementLevelLiquidCode",
    "ElementCreationResult",
    "SectionOutputData",
]
