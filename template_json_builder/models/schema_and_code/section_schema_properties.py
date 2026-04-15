from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, RootModel
from typing import Union
from template_json_builder.models.schema_and_code import element_level_properties

class ControlFieldData(BaseModel):
    """
    Data class to encapsulate control field information.
    """
    control_field_id: str = Field(
        ..., description="Control field ID associated with this element."
    )
    control_field_value: str = Field(
        ..., description="Control field value for the element's behavior."
    )


class ControlVariablesData(BaseModel):
    """
    Data class to represent control variables for an element.
    """
    element_id: str = Field(..., description="Unique identifier for the element.")
    element_type: str = Field(..., description="Type of the element (e.g., 'text', 'image').")
    is_element_inside_block: bool = Field(
        ..., description="Indicates if the element is inside a block."
    )
    block_type: Optional[str] = Field(
        None, description="The block type this element belongs to, if applicable."
    )
    control_field_label: Optional[str] = Field(
        None, description="Label for the control field."
    )


class SectionElementDef(BaseModel):
    """
    Represents an element definition with auto-population metadata and either control or code generation data.
    """
    is_control_variable: bool = Field(
        ..., description="Indicates if the element is a control variable."
    )
    element_data: Union[element_level_properties.ElementCodeGenerationData, ControlVariablesData] = Field(
        ..., description="Either ElementCodeGenerationData or ControlVariablesData based on the element type."
    )
    control_field_data: Optional[ControlFieldData] = Field(
        None, description="Control field data, only relevant if the element is not a control variable."
    )


class SectionData(BaseModel):
    """
    Represents the core details of a single section, including its liquid file name and elements.
    """
    section_liquid_file_name: str = Field(
        ..., description="Liquid file name for the section."
    )
    section_name: str = Field(..., description="Human-readable name for the section.")
    elements: List[SectionElementDef] = Field(
        ..., description="List of elements inside the section."
    )
