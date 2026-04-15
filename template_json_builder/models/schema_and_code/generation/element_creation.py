from typing import List, Optional
from pydantic import BaseModel, Field
from template_json_builder.models.schema_and_code.generation.liquid_code_generation import ElementLevelLiquidCode

class ElementCreationResult(BaseModel):
    """
    Dataclass to encapsulate the result of processing a regular element.
    Contains all generated artifacts such as schema, CSS, HTML, and JavaScript.
    """
    section_settings_schema: List[dict] = Field(
        ...,
        description="The schema settings specific to the section level for this element."
    )
    block_type_to_block_settings_schema: dict = Field(
        ...,
        description="The schema settings specific to blocks, grouped by block type."
    )
    css_class_names: List[str] = Field(
        ...,
        description="The list of CSS class names generated for this element."
    )
    css_strings_output: str = Field(
        ...,
        description="The complete CSS rules generated for this element."
    )
    custom_css_class_list: List[str] = Field(
        ...,
        description="A list of custom CSS class names created for this element."
    )
    custom_css_string: str = Field(
        ...,
        description="The placeholder custom CSS string for this element."
    )
    html_code: Optional[ElementLevelLiquidCode] = Field(
        None,
        description="The generated HTML code for this element, if applicable."
    )
    js_code: Optional[str] = Field(
        None,
        description="The generated JavaScript code for this element, if applicable."
    )
