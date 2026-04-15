from enum import Enum
from typing import List, Optional, Iterable
import re
from pydantic import BaseModel, Field, field_validator, ConfigDict

class SectionMetadata(BaseModel):
    model_config = ConfigDict(use_enum_values=True)  # JSON dumps enums as their string values

    template_name: Optional[str] = None
    dev_task_id: Optional[str] = None
    section_index: Optional[str] = None   # keep as str to match sheet schema
    section_id: Optional[str] = None
    screenshot_url_desktop: Optional[str] = None
    L0: Optional[str] = None
    L1: Optional[str] = None
    section_description_content: Optional[str] = None
    section_description_styling: Optional[str] = None
    section_description_layout: Optional[str] = None
    copy_positioning: Optional[str] = None
    required_providers_content: Optional[List[str]] = Field(default_factory=list)
    required_providers_media: Optional[List[str]] = Field(default_factory=list)

    @field_validator("required_providers_content", "required_providers_media", mode="before")
    @classmethod
    def _coerce_providers(cls, v):
        if v is None:
            return []
        # If given as a CSV / newline string
        if isinstance(v, str):
            tokens = [t.strip() for t in re.split(r"[,\n]+", v) if t.strip()]
            return cls._normalize_list(tokens)

        # If already a list/iterable (of strings or enums)
        if isinstance(v, Iterable) and not isinstance(v, (str, bytes, dict)):
            return cls._normalize_list(list(v))

        # Otherwise let Pydantic try (will error if invalid)
        return v

    @staticmethod
    def _normalize_list(items: List[object]) -> List[str]:
        out: List[str] = []
        seen = set()
        for item in items:
            if isinstance(item, str):
                val = item
            if val not in seen:
                seen.add(val)
                out.append(val)
        return out