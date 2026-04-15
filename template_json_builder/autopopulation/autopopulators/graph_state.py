# graph_state.py
from __future__ import annotations
from typing import Dict, List, Optional, Literal, Any
from pydantic import BaseModel, Field
from typing import Dict, Any, List, TypedDict, Annotated
from operator import add

# ---- Your existing models ---------------------------------------------------
from template_json_builder.models.autopop_dataclasses.pipeline_dataclasses import (
    TemplateContext, SectionContext
)
from template_json_builder.models.autopop_dataclasses.prompt_spec.brand_palette import BrandStylePack
from template_json_builder.models.schema_and_code.element_level_properties import AutopopulationModuleTypes
from template_json_builder.autopopulation.section_parser import SectionTemplateJsonGeneration
from template_json_builder.autopopulation.autopopulators.module_registry.types import RegistryProfile


# Stages at which you APPLY changes (used for materialize() and snapshot labels)
StageKey = Literal[
    "START",
    "CONTAINER_COLOR_APPLY",
    "ELEMENT_COLOR_APPLY",
    "SEMANTIC_AND_STYLING_APPLY",
    "CONTENT_TEXT_APPLY",
    "CONTENT_MEDIA_APPLY",
    "FINAL_APPLY"
]

# For UI snapshots
SnapshotLabel = Literal[
    "T0_start",
    "T1_container_color_applied",
    "T2_element_colors_applied",
    "T3_semantic_styling_applied",
    "T4_text_applied",
    "T5_media_applied",
    "T6_final",
    # Semantic element graph workflow snapshots
    "SE1_recreate_population_complete",
    "SE2_brand_pack_creation_complete",
]

# Which module patches are allowed to merge at each apply stage
APPLY_MASKS: Dict[StageKey, List[AutopopulationModuleTypes]] = {
    "START": [
        AutopopulationModuleTypes.CONTENT, 
        AutopopulationModuleTypes.LAYOUT_CONTROL, AutopopulationModuleTypes.LAYOUT_FONT_SIZE, 
        AutopopulationModuleTypes.ADA, AutopopulationModuleTypes.JOURNEY, 
        AutopopulationModuleTypes.PERFORMANCE
    ],
    
    "CONTAINER_COLOR_APPLY": [AutopopulationModuleTypes.CONTAINER_COLOR],

    "ELEMENT_COLOR_APPLY": [
        AutopopulationModuleTypes.ELEMENT_BUTTON_COLOR, 
        AutopopulationModuleTypes.ELEMENT_TEXT_COLOR,
        AutopopulationModuleTypes.ELEMENT_MISC_COLOR,
    ],

    "SEMANTIC_AND_STYLING_APPLY": [
        AutopopulationModuleTypes.SEMANTIC_NAME, 
        AutopopulationModuleTypes.STYLING_MODULE
    ],

    "CONTENT_TEXT_APPLY": [AutopopulationModuleTypes.CONTENT_TEXT],

    "CONTENT_MEDIA_APPLY": [
        AutopopulationModuleTypes.CONTENT_IMAGE, 
        AutopopulationModuleTypes.CONTENT_VIDEO,
        AutopopulationModuleTypes.CONTENT_PRODUCT
    ],

    "FINAL_APPLY": [],
}

# Map apply stage → UI snapshot label
SNAPSHOT_LABEL: Dict[StageKey, SnapshotLabel] = {
    "START": "T0_start",
    "CONTAINER_COLOR_APPLY": "T1_container_color_applied",
    "ELEMENT_COLOR_APPLY": "T2_element_colors_applied",
    "SEMANTIC_AND_STYLING_APPLY": "T3_semantic_styling_applied",
    "CONTENT_TEXT_APPLY": "T4_text_applied",
    "CONTENT_MEDIA_APPLY": "T5_media_applied",
    "FINAL_APPLY": "T6_final",
}


# ============================================================================
# Runtime containers (mutate during the run)
# ============================================================================

class AutopopCodeDependencies(BaseModel):
    """
    Code and data dependencies for autopopulation.
    
    This model contains the parsed sections, original JSON, and code generation
    data that are created during the input creation phase and used throughout
    the autopopulation process.
    """
    parsed_sections: Optional[List[SectionTemplateJsonGeneration]] = Field(
        default=None, description="List of parsed sections ready for autopopulation"
    )
    original_json: Optional[Dict[str, Any]] = Field(
        default=None, description="Original template JSON for validation purposes"
    )


class AutopopDataDependencies(BaseModel):
    """
    Data dependencies for autopopulation.
    """
    brand_stylepack_data: Optional[BrandStylePack] = Field(default=None, description="Brand stylepack data")
    section_wise_brand_stylepack_data: Optional[Dict[str, BrandStylePack]] = Field(default=None, description="Section wise brand stylepack data")
    section_metadata_data: Optional[Dict[str, Any]] = Field(default=None, description="Section metadata data")
    image_dimensions_metadata_data: Optional[Dict[str, Any]] = Field(default=None, description="Image dimensions metadata data")
    elements_parents_metadata_data: Optional[List[Dict[str, Any]]] = Field(default=None, description="Elements parents metadata data")
    semantic_name_description_data: Optional[Dict[str, Any]] = Field(default=None, description="Semantic name description mapping data")
    
    

class AgentsTemplateContext(BaseModel):
    """
    Agents context for the template and sections.
    """
    template_context: TemplateContext
    sections: Dict[str, SectionContext]


class AutopopulationImmutableState(BaseModel):
    """
    Immutable state for the autopopulation process.
    """
    # This is required to call the autopopulation pipeline.
    code_dependencies: AutopopCodeDependencies
    data_dependencies: AutopopDataDependencies
    registry_profile: RegistryProfile
    
    # We invoke the pipeline once with above data and create this context.
    # This is required to call the autopopulation pipeline.
    agents_context: AgentsTemplateContext


class AutopopulationOutputSnapshot(BaseModel):
    """
    Renderable checkpoint for the UI (and for resume/replay).
    """
    label: SnapshotLabel
    stage: Optional[StageKey] = None
    template_json: Dict[str, Any]
    custom_css: Optional[str] = None
    summary: Dict[str, Any] = Field(default_factory=dict)


def deep_merge(a: Dict[str, Any], b: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(a)
    for k, v in b.items():
        if k in out and isinstance(out[k], dict) and isinstance(v, dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = v      # last-writer-wins for scalars/lists
    return out


# AutopopulationLangGraphAgentsState TypedDict with reducers (outer shell)
# We use typed dicts instead of dataclasses because they are more flexible and 
# can be easily serialized and deserialized and used with langgraph.
# So the idea is that we have a typed dict that we can use to store the state of the autopopulation process.
# The immutable field is the state that is never updated after start.
# The agent_outputs field is the state that is updated by the agents.
# The snapshots field is the state that is updated by the materializer.
# The logs field is the state that is updated by the logs.
# The errors field is the state that is updated by the errors.
# The meta field is the state that is updated by the meta.
class AutopopulationLangGraphAgentsState(TypedDict):
    # Store brand and entity url for calling data providers.
    brand_url: str
    entity_url: str

    # Store a small pointer, not the heavy model:
    immutable_ref: Dict[str, Any]                         # {"run_id": "...", "version": "...", "hash": "...", ...}
    
    # Store both agents input and output for debugging purposes.
    agent_inputs: Annotated[Dict[str, Any], deep_merge]     # agents append here
    agent_outputs: Annotated[Dict[str, Any], deep_merge]    # agents append here
    
    # Save snapshots.
    snapshots: Annotated[Dict[str, Any], deep_merge]        # materializer writes new labels
    logs: Annotated[List[Dict[str, Any]], add]              # append-only
    errors: Annotated[List[Dict[str, Any]], add]            # append-only
    meta: Annotated[Dict[str, Any], deep_merge]             # small metadata
    
    # whether to bypass prompt cache.
    bypass_prompt_cache: bool = False
    is_dev_mode: bool = False
