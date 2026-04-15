import json
import hashlib
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List, Tuple
from motor.motor_asyncio import AsyncIOMotorClient
from template_json_builder.builders import build_template_versions_response
from template_json_builder.db.queries import SECTION_REPO_PROD_DB
from template_json_builder.builders import autopop_dependency_builder
from template_json_builder.autopopulation.autopopulators import template_autopopulator
from template_json_builder.autopopulation.autopopulators.module_registry.types import RegistryProfile
from template_json_builder.autopopulation.autopopulators.graph_state import AutopopulationImmutableState


def _hash_json_bytes(d: Dict[str, Any]) -> Dict[str, int | str]:
    payload = json.dumps(d, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return {
        "bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
    }

def _utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

async def build_langgraph_input(
    section_id_list: List[str], 
    mongo_client: AsyncIOMotorClient,
    store: any,
    run_id: str,
    brand_url: Optional[str] = "",
    entity_url: Optional[str] = "",
    bypass_prompt_cache: bool = False,
    json_safe_stats: bool = True,         # only used to compute size/hash in pointer
    extra_meta: Optional[Dict[str, Any]] = None,
    is_dev_mode: bool = False,
    palette_and_fonts_input: Optional[Dict[str, Any]] = None,
    template_unique_section_id_map: Optional[Dict[str, str]] = None,
    populated_template_json_override: Optional[Tuple[Dict[str, Any], List]] = None,
) -> Dict[str, Any]:
    db_instance = mongo_client[SECTION_REPO_PROD_DB]
    template_output = await build_template_versions_response(
        section_id_list=section_id_list,
        db_instance=db_instance,
        populated_template_json_override=populated_template_json_override,
        template_unique_section_id_map=template_unique_section_id_map
    )

    data_deps = await autopop_dependency_builder.build_data_dependencies(
        template_output=template_output,
        brand_url=brand_url,
        mongo_client=mongo_client,
        palette_and_fonts_input=palette_and_fonts_input
    )
    code_deps = await autopop_dependency_builder.build_code_dependencies(
        template_output=template_output
    )

    template_autopopulator_context = template_autopopulator.TemplateAutopopulator(
        code_dependencies=code_deps,
        data_dependencies=data_deps,
        registry_profile=RegistryProfile.REAL_POPULATION,
        agent_outputs={},
        enforce_data_exists=True
    )

    agents_context = template_autopopulator_context.build_agents_context()
    imm = AutopopulationImmutableState(
        code_dependencies=code_deps,
        data_dependencies=data_deps,
        registry_profile=RegistryProfile.REAL_POPULATION,
        agents_context=agents_context
    )

    # 1) Put the heavy pydantic model in the store
    await store.put(run_id, imm)

    # 2) Build a small pointer (include size/hash for debugging)
    stats: Dict[str, Any] = {}
    if json_safe_stats:
        try:
            d = imm.model_dump(mode="json", exclude_none=True)
            stats = _hash_json_bytes(d)
        except Exception:
            stats = {}

    immutable_ref = {
        "run_id": run_id,
        "created_at": _utc_iso(),
        **stats,   # {"bytes":..., "sha256":...} if available
    }

    # 3) Return the initial LangGraph state (tiny)
    return {
        "immutable_ref": immutable_ref,
        "agent_outputs": {},
        "agent_inputs": {},
        "brand_url": brand_url,
        "entity_url": entity_url,
        "bypass_prompt_cache": bypass_prompt_cache,
        "snapshots": {},
        "logs": [{"ts": _utc_iso(), "level": "info", "run_id": run_id, "msg": "run started"}],
        "errors": [],
        "meta": {
            "run_id": run_id,
            "created_at": _utc_iso(),
            **(extra_meta or {}),
        },
        "is_dev_mode": is_dev_mode,
    }