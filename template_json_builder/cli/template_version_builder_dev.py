"""
Dev harness for the template version builder + autopopulation flow (formerly
template_version_builder.ipynb). Requires a reachable MongoDB with section data.

  poetry run template-json-builder-dev
  MONGO_URI=mongodb://localhost:27020/ poetry run template-json-builder-dev
  poetry run template-json-builder-dev --dry-run
"""

from __future__ import annotations

import argparse
import asyncio
import os
from typing import Any, Dict

from template_json_builder.autopopulation.autopopulators import template_autopopulator
from template_json_builder.autopopulation.autopopulators.graph_state import (
    AutopopulationImmutableState,
)
from template_json_builder.autopopulation.autopopulators.module_registry.types import (
    RegistryProfile,
)
from template_json_builder.builders import autopop_dependency_builder
from template_json_builder.builders import build_template_versions_response
from template_json_builder.db.connection import get_async_mongo_client_from_uri
from template_json_builder.db.queries import SECTION_REPO_PROD_DB
from template_json_builder.ipsum_lorem_agents.agent_utils import content_agent_utils
from template_json_builder.ipsum_lorem_agents.default_content_provider import (
    html_content_generator,
)
from template_json_builder.models.schema_and_code.element_level_properties import (
    AutopopulationModuleTypes,
)
from template_json_builder.utils.section_mapping_utils import build_template_unique_section_id_map

DEFAULT_SECTION_IDS = [
    "69666d3ddb7c2f2d24b582a2",
    "69666ae6db7c2f2d24b5814e",
    "69666d23db7c2f2d24b58296",
    "69666c93db7c2f2d24b58242",
    "69666d8adb7c2f2d24b582ce",
    "69666d78db7c2f2d24b582c2",
]


def _parse_section_ids(raw: str | None) -> list[str]:
    if not raw or not raw.strip():
        return list(DEFAULT_SECTION_IDS)
    return [s.strip() for s in raw.split(",") if s.strip()]


async def _run(mongo_uri: str, section_ids: list[str]) -> None:
    client = get_async_mongo_client_from_uri(mongo_uri)
    try:
        db_instance = client[SECTION_REPO_PROD_DB]
        template_unique_section_id_map = build_template_unique_section_id_map(section_ids)
        template_output = await build_template_versions_response(
            section_id_list=section_ids,
            db_instance=db_instance,
            template_unique_section_id_map=template_unique_section_id_map,
        )

        palette_input = {
            "primary": "#FF6B35",
            "secondary": "#1A0F0A",
            "accent": "#FFB627",
            "background": "#FFFFFF",
            "palette_id": "friendly-3",
            "category": "friendly",
        }
        font_family = '"Londrina Solid", sans-serif'

        data_deps = await autopop_dependency_builder.build_data_dependencies(
            template_output=template_output,
            brand_url=None,
            mongo_client=client,
            palette_and_fonts_input={
                "palette_input": palette_input,
                "font_family": font_family,
            },
        )
        code_deps = await autopop_dependency_builder.build_code_dependencies(
            template_output=template_output
        )

        template_autopopulator_context = template_autopopulator.TemplateAutopopulator(
            code_dependencies=code_deps,
            data_dependencies=data_deps,
            registry_profile=RegistryProfile.REAL_POPULATION,
            agent_outputs={},
            enforce_data_exists=True,
        )
        agents_context = template_autopopulator_context.build_agents_context()
        imm = AutopopulationImmutableState(
            code_dependencies=code_deps,
            data_dependencies=data_deps,
            registry_profile=RegistryProfile.REAL_POPULATION,
            agents_context=agents_context,
        )

        template_autopopulator_generation = template_autopopulator.TemplateAutopopulator(
            code_dependencies=code_deps,
            data_dependencies=data_deps,
            registry_profile=RegistryProfile.RECREATE_POPULATION,
            agent_outputs={},
            enforce_data_exists=True,
        )
        result = template_autopopulator_generation.process_and_generate(
            use_expanded_format=True
        )
        print(
            "process_and_generate:",
            {
                "sections_processed": result.get("sections_processed"),
                "sections_autopopulated": result.get("sections_autopopulated"),
                "template_json_keys": len(result.get("template_json", {})),
            },
        )

        module_name = AutopopulationModuleTypes.CONTENT_HTML.value
        agent_inputs_by_section: Dict[str, Any] = {}
        agent_outputs_by_section: Dict[str, Any] = {}

        for section_id in imm.agents_context.sections.keys():
            section_context = imm.agents_context.sections[section_id]
            if module_name not in section_context.section_module_level_context:
                continue

            agent_input = content_agent_utils.section_specific_content_html_module(
                imm, section_id=section_id
            )
            if not agent_input.element_info:
                continue

            agent_output = html_content_generator.build_html_content_from_placeholder(
                agent_input
            )
            agent_inputs_by_section[section_id] = agent_input.model_dump()
            agent_outputs_by_section[section_id] = agent_output.model_dump()

        print(
            "html content placeholder pass:",
            {
                "sections_with_agent_input": len(agent_inputs_by_section),
                "sections_with_agent_output": len(agent_outputs_by_section),
            },
        )
    finally:
        client.close()


async def _async_main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the template version builder dev flow (Mongo + autopopulation)."
    )
    parser.add_argument(
        "--mongo-uri",
        default=os.environ.get("MONGO_URI", "mongodb://localhost:27020/"),
        help="MongoDB URI (default: $MONGO_URI or local 27020)",
    )
    parser.add_argument(
        "--section-ids",
        default=None,
        help="Comma-separated section ids (default: built-in sample list)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Load imports only; do not connect to MongoDB.",
    )
    args = parser.parse_args()

    if args.dry_run:
        return

    section_ids = _parse_section_ids(args.section_ids)
    await _run(args.mongo_uri, section_ids)


def main() -> None:
    asyncio.run(_async_main())


if __name__ == "__main__":
    main()
