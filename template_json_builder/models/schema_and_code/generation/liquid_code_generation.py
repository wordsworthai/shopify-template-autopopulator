from typing import Dict, Optional, Any
from pydantic import BaseModel, Field

class ElementLevelLiquidCode(BaseModel):
    liquid_code: str
    snippets: Dict[str, str]
    js_assets: Optional[Dict[str, str]] = Field(default_factory=dict)
    css_assets: Optional[Dict[str, str]] = Field(default_factory=dict)
    is_element_inside_block: bool = False
    block_type: Optional[str] = None
    element_type: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)
