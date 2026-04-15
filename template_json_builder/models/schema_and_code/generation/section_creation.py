from typing import List, Dict, Tuple
from pydantic import BaseModel, Field
from template_json_builder.models.schema_and_code import section_schema_properties
from template_json_builder.models.schema_and_code.generation import element_creation
from template_json_builder.models.schema_and_code import element_level_properties
from template_json_builder.models.schema_and_code.generation.liquid_code_generation import ElementLevelLiquidCode

class SectionOutputData(BaseModel):
    """
    Dataclass to represent all relevant information for a section.
    Contains metadata, schema, CSS, HTML, developer sheet rows, and tracking information.
    """
    section_liquid_filename: str = Field(
        ..., description="Unique identifier for the section (e.g., liquid file name)."
    )
    section_name: str = Field(
        ..., description="Human-readable name of the section."
    )
    section_schema: element_level_properties.SchemaGenerationResult = Field(
        ..., description="The complete Shopify-compatible schema for this section."
    )
    css_definitions: str = Field(
        ..., description="The combined regular CSS for all elements in the section."
    )
    custom_css_definitions: str = Field(
        ..., description="The combined custom CSS placeholders for all elements in the section."
    )
    html_code: ElementLevelLiquidCode = Field(
        ..., description="The combined HTML code for all elements in this section."
    )
    section_elements: List[Tuple[section_schema_properties.SectionElementDef, element_creation.ElementCreationResult]] = Field(
        ..., description=(
            "A list of tuples for tracking purposes. Each tuple contains: "
            "(1) SectionElementDef representing the element definition, and "
            "(2) ElementCreationResult with generated artifacts for the element."
        )
    )
