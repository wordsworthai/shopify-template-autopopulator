import json
from typing import Dict, Optional, Any, Mapping
from template_json_builder.utils.section_metadata_providers.sections_metadata.models import SectionMetadata

class SectionMetadataProvider:
    """
    """
    def __init__(self, payload, meta: Optional[Dict[str, Any]] = None):
        # Accept JSON string
        if isinstance(payload, str):
            payload = json.loads(payload)

        self._sections: Dict[str, SectionMetadata] = {}

        # Case C: already a mapping of SectionMetadata
        if isinstance(payload, Mapping) and payload and 'sections' not in payload \
           and all(isinstance(v, SectionMetadata) for v in payload.values()):
            self._sections = dict(payload)  # shallow copy
            self.meta = meta or {}
            return

        # Case B: serialized dict with "sections"
        if isinstance(payload, Mapping) and 'sections' in payload:
            sections_raw = payload.get('sections') or {}
            self._sections = {
                sid: (v if isinstance(v, SectionMetadata) else SectionMetadata(**v))
                for sid, v in sections_raw.items()
            }
            return

        raise TypeError(
            "SectionMetadataLoader expects a JSON string, a dict with 'sections', "
            "or a Mapping[str, SectionMetadata]."
        )

    # ------------ Queries ------------
    def get(self, section_id: str) -> Optional[SectionMetadata]:
        return self._sections.get(section_id)