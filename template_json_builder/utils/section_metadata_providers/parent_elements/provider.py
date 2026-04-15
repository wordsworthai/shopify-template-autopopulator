# --- parent_resolver.py ---
from dataclasses import dataclass
from typing import Optional, Dict, Tuple, List

BASE_BLOCK_TYPE = "wwai_base_settings"

def _canon_section_id(sid: str) -> str:
    return sid.split("template--", 1)[-1] if sid and sid.startswith("template--") else sid

def _canon_block_type(bt: Optional[str]) -> str:
    return bt or BASE_BLOCK_TYPE

@dataclass(frozen=True)
class ElemKey:
    section_id: str
    element_id: str
    block_type: str

class AutoPopParentResolver:
    """
    Usage:
      resolver = AutoPopParentResolver(raw_rows_from_mongo)  # raw sheet rows
      resolver.initialize_with_code_dependencies(code_deps)
      parent_eid, parent_bt = resolver.get_parent_key(section_id, element_id, block_type)
      parent_element = resolver.get_parent_element(section_id, element_id, block_type)
    """
    def __init__(self, raw_rows: List[dict]):
        self.raw_rows = raw_rows  # stored raw, no processing at ingestion
        # (section, elem_id, block_type) -> (parent_elem_id, parent_block_type)
        parent_by_key: Dict[ElemKey, Tuple[str, str]] = {}
        for r in raw_rows:
            sid = _canon_section_id(r["section_id"])
            eid = r["element_id"]
            bt  = _canon_block_type(r.get("block_type"))
            peid = r.get("parent_element_id")
            assert peid is not None

            pbt  = (r.get("parent_block_type"))
            assert pbt is not None

            k = ElemKey(sid, eid, bt)
            if k in parent_by_key:
                raise ValueError(f"Duplicate mapping for {k}")
            parent_by_key[k] = (peid, pbt)
        self._parent_by_key = parent_by_key
        # Filled after code deps attach:
        self._element_by_key: Dict[ElemKey, object] = {}


    def initialize_with_code_dependencies(self, code_deps) -> None:
        """Builds (section, elem_id, block_type) -> element from your parsed code."""
        element_by_key: Dict[ElemKey, object] = {}
        for ps in code_deps.parsed_sections:
            sid = _canon_section_id(ps.id)
            for el in ps.elements:
                if getattr(el.codegen, "is_control_variable", False):
                    continue
                eid = el.codegen.element_data.element_id
                bt  = _canon_block_type(el.codegen.element_data.block_type)
                element_by_key[ElemKey(sid, eid, bt)] = el
        self._element_by_key = element_by_key
        self._validate_pairs()

    # --- Queries ---
    def get_parent_key(self, section_id: str, element_id: str, block_type: Optional[str]) -> Tuple[Optional[str], Optional[str]]:
        k = ElemKey(_canon_section_id(section_id), element_id, _canon_block_type(block_type))
        return self._parent_by_key.get(k, (None, None))

    def get_parent_element(self, section_id: str, element_id: str, block_type: Optional[str]):
        peid, pbt = self.get_parent_key(section_id, element_id, block_type)
        return self._element_by_key.get(ElemKey(_canon_section_id(section_id), peid, pbt))

    def get_section_id_lookup_key(self, parsed_section_id: str):
        return _canon_section_id(parsed_section_id)

    # --- Validation with crisp errors (kept separate from asserts for prod) ---
    def _validate_pairs(self) -> None:
        missing_mapping, missing_parent = [], []
        for k in self._element_by_key:
            element_type = self._element_by_key[k].codegen.element_data.element_info.element_type
            if element_type == 'outer_container':
                continue

            if k not in self._parent_by_key:
                missing_mapping.append(k)
                continue
            peid, pbt = self._parent_by_key[k]
            if ElemKey(k.section_id, peid, pbt) not in self._element_by_key:
                missing_parent.append((k, ElemKey(k.section_id, peid, pbt)))

        if missing_mapping or missing_parent:
            msgs = []
            if missing_mapping:
                msgs.append(f"Missing parent-layout rows for {len(missing_mapping)} elements "
                            f"(e.g. {missing_mapping[:3]})")
            if missing_parent:
                msgs.append(f"Parent element(s) not present in code for {len(missing_parent)} cases "
                            f"(e.g. {missing_parent[:3]})")
            raise AssertionError(" | ".join(msgs))
