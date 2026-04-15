# Usage

## Installation

```bash
git clone <repository-url>
cd template_json_builder
poetry install
cp .env.example .env  # fill in MONGO_URI at minimum
```

---

## Configuration

| Variable | Purpose | Default |
|----------|---------|---------|
| `MONGO_URI` | MongoDB connection string | `mongodb://localhost:27020/` |
| `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` | S3 credentials | — (optional) |
| `S3_BUCKET_NAME` / `S3_BUCKET_REGION` | S3 bucket config | — (optional) |
| `GOOGLE_APPLICATION_CREDENTIALS` | Google service account JSON | — (optional) |

---

## 1. Explore available sections

Before building a template, check what sections exist in the repository:

```bash
# Smoke test (no database needed)
poetry run section-repository-check --dry-run

# Query the section repository
poetry run section-repository-check --mongo-uri "mongodb://localhost:27020/"
```

This prints: total section count, L0 categories (e.g., banner, product grid, testimonial) with counts, available tags, and statuses. Use it to discover which sections are available and find section IDs.

```python
# Programmatic access
from template_json_builder.db.connection import get_async_mongo_client_from_uri
from template_json_builder.db import (
    SECTION_REPO_PROD_DB,
    fetch_sections_with_metadata,
    get_unique_l0_categories,
    get_sections_by_l0,
)

client = get_async_mongo_client_from_uri("mongodb://localhost:27020/")
db = client[SECTION_REPO_PROD_DB]

# List all sections with their metadata
sections = await fetch_sections_with_metadata(db=db)

# Browse by category
categories = await get_unique_l0_categories(db=db)
banner_sections = await get_sections_by_l0(db=db, l0_category="banner")
```

---

## 2. Build agent context from a template

Once you've selected sections, the pipeline fetches them from MongoDB, splits every element's open fields into typed modules, and builds structured context for LangGraph agents.

```python
from template_json_builder.builders import build_template_versions_response
from template_json_builder.builders import autopop_dependency_builder
from template_json_builder.autopopulation.autopopulators.template_autopopulator import TemplateAutopopulator
from template_json_builder.autopopulation.autopopulators.graph_state import AutopopulationImmutableState
from template_json_builder.autopopulation.autopopulators.module_registry.types import RegistryProfile

section_ids = ["69666d3ddb7c2f2d24b582a2", "69666ae6db7c2f2d24b5814e"]

# Step 1: Fetch sections and build template structure
template_output = await build_template_versions_response(
    section_id_list=section_ids,
    db_instance=db,
)

# Step 2: Build dependencies
# - data_deps: brand palette, fonts, media metadata
# - code_deps: schemas, codeblocks, element properties
palette_input = {
    "primary": "#FF6B35", "secondary": "#1A0F0A",
    "accent": "#FFB627", "background": "#FFFFFF",
    "palette_id": "friendly-3", "category": "friendly",
}
data_deps = await autopop_dependency_builder.build_data_dependencies(
    template_output=template_output,
    mongo_client=client,
    palette_and_fonts_input={
        "palette_input": palette_input,
        "font_family": '"Londrina Solid", sans-serif',
    },
)
code_deps = await autopop_dependency_builder.build_code_dependencies(template_output)

# Step 3: Build agent context
# REAL_POPULATION profile splits element settings into modules
# and builds structured JSON context per module type
autopopulator = TemplateAutopopulator(
    code_dependencies=code_deps,
    data_dependencies=data_deps,
    registry_profile=RegistryProfile.REAL_POPULATION,
    agent_outputs={},
)
agents_context = autopopulator.build_agents_context()

# Package into immutable state for agents
immutable_state = AutopopulationImmutableState(
    code_dependencies=code_deps,
    data_dependencies=data_deps,
    registry_profile=RegistryProfile.REAL_POPULATION,
    agents_context=agents_context,
)

# agents_context.sections is a dict[section_id → SectionContext]
# Each SectionContext has module-level context per AutopopulationModuleTypes
# (CONTENT_TEXT, CONTENT_IMAGE, CONTAINER_COLOR, etc.)
# → Send this to your LangGraph agents
```

---

## 3. Marry agent outputs into final template JSON

When agents return their responses, a second `TemplateAutopopulator` with `RECREATE_POPULATION` profile consumes the outputs and merges them back into the template structure:

```python
# Step 4: Merge agent outputs into populated template JSON
autopopulator_merge = TemplateAutopopulator(
    code_dependencies=code_deps,
    data_dependencies=data_deps,
    registry_profile=RegistryProfile.RECREATE_POPULATION,
    agent_outputs={},  # or pass actual agent outputs
)
result = autopopulator_merge.process_and_generate(use_expanded_format=True)

# result contains:
# - "sections_processed": number of sections handled
# - "sections_autopopulated": number successfully populated
# - "template_json": the final populated Shopify template JSON
# - "template_json_keys": count of keys in the output
```

---

## Testing without real agents

The repo includes mock agents for testing the full flow without LangGraph. The `ipsum_lorem_agents` module provides placeholder content generators that follow the same input/output contract as real agents:

```python
from template_json_builder.ipsum_lorem_agents.agent_utils import content_agent_utils
from template_json_builder.ipsum_lorem_agents.default_content_provider import html_content_generator
from template_json_builder.models.schema_and_code.element_level_properties import AutopopulationModuleTypes

module_name = AutopopulationModuleTypes.CONTENT_HTML.value

for section_id in immutable_state.agents_context.sections:
    section_context = immutable_state.agents_context.sections[section_id]
    if module_name not in section_context.section_module_level_context:
        continue

    # Build agent input for this section's HTML content module
    agent_input = content_agent_utils.section_specific_content_html_module(
        immutable_state, section_id=section_id
    )

    # Generate placeholder output (mock agent)
    agent_output = html_content_generator.build_html_content_from_placeholder(agent_input)
```

The dev CLI (`template-json-builder-dev`) runs this exact flow end-to-end:

```bash
poetry run template-json-builder-dev --mongo-uri "mongodb://localhost:27020/"
```

---

## CLI Reference

### `section-repository-check`

| Argument | Description | Default |
|----------|-------------|---------|
| `--mongo-uri` | MongoDB connection URI | `$MONGO_URI` or `mongodb://localhost:27020/` |
| `--dry-run` | Import check only — skip DB connection | — |

### `template-json-builder-dev`

| Argument | Description | Default |
|----------|-------------|---------|
| `--mongo-uri` | MongoDB connection URI | `$MONGO_URI` or `mongodb://localhost:27020/` |
| `--section-ids` | Comma-separated section ObjectIds | Built-in sample IDs |
| `--dry-run` | Import check only — skip DB connection | — |

---

## Logging

Only `ERROR` messages shown by default:

```bash
export TEMPLATE_JSON_BUILDER_LOG_LEVEL=INFO
export TEMPLATE_JSON_BUILDER_SUPPRESS_WARNINGS=false
export TEMPLATE_JSON_BUILDER_SUPPRESS_DEBUG=false
```

```python
from template_json_builder.logging_config import configure_logging
configure_logging(suppress_warnings=False, suppress_debug=False)
```
