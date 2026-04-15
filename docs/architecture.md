# Architecture

## Why this exists

Shopify themes are built section-by-section: a hero, a product grid, a testimonial block. Each section has a **schema** defining its configurable settings — text fields, image slots, color pickers, layout toggles. A `templates/<page>.json` file declares which sections to render and with what settings.

When you have 200+ reusable sections and need to produce landing pages for many different brands, manually filling in every setting for every section is the bottleneck. This repo automates that: given a template recipe and a brand identity, it produces a fully populated template JSON.

## The three-phase architecture

The pipeline is organized around three concerns:

```
┌─────────────────────────────────────────────────────────────┐
│  1. SECTION REPOSITORY                                      │
│     MongoDB stores sections, schemas, metadata, codeblocks  │
│     → Fetch and parse into typed ProdSectionDocuments        │
│     → Build template version structure                       │
└──────────────────────────┬──────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│  2. MODULE SPLIT + CONTEXT BUILDING                         │
│     Every element setting is classified by module type       │
│     (CONTENT_TEXT, CONTENT_IMAGE, CONTAINER_COLOR, etc.)    │
│     → Build AgentsTemplateContext: structured JSON input     │
│       scoped at template → section → element level          │
│     → This is what external LangGraph agents consume        │
└──────────────────────────┬──────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│  3. AGENT MARRIAGE + MERGE                                  │
│     Agent responses come back per module type                │
│     → Populators apply outputs at template/section/element  │
│       scope (hierarchical: template → section → element)    │
│     → Module merger combines all module outputs into each    │
│       element's final generated_settings                    │
│     → Output: fully populated template JSON                 │
└─────────────────────────────────────────────────────────────┘
```

## Core architecture choices

### Module type system

Every configurable setting on every element is classified into a **module type** via the `AutopopulationModuleTypes` enum:

- **Content modules**: `CONTENT_TEXT`, `CONTENT_IMAGE`, `CONTENT_VIDEO`, `CONTENT_HTML`, `CONTENT_PRODUCT`, `CONTENT_DEFAULT`
- **Color modules**: `ELEMENT_TEXT_COLOR`, `ELEMENT_MISC_COLOR`, `CONTAINER_COLOR`
- **Structural modules**: `SEMANTIC_NAME`, `LAYOUT_CONTROL`, `STYLING_MODULE`, `ADA`, `JOURNEY`, `PERFORMANCE`

This classification drives the entire pipeline. The **module splitter** groups each element's settings by type. The **context builder** creates per-module input for agents. The **registry** routes each module type to the correct populator. Adding a new module type means: add to the enum, handle in the splitter, implement a populator, register it.

Module type assignments originate from the Element Level Properties (ELP) registry — that defines what every element type's fields mean and which module handles each one. See [Code Generation](code-generation.md) for the full authoring workflow.

### Registry-based populator dispatch

Populators are selected at runtime via `ModuleRegistry`, keyed by `(AutopopulationModuleTypes, RegistryProfile)`. The `RegistryProfile` enum controls which set of populators runs:

- `REAL_POPULATION` — builds context for external LangGraph agents (phase 1: context out)
- `RECREATE_POPULATION` — consumes agent outputs and produces populated settings (phase 2: merge back)

This two-phase design means the pipeline can run context building and agent execution independently — agents can be swapped, retried, or run in parallel without changing the core pipeline. It also means you can test the full flow without real agents: the `ipsum_lorem_agents` module provides mock agents that follow the same input/output contract, generating placeholder content for any module type.

### Hierarchical population scopes

Population runs top-down through three scopes:

1. **Template-level** — decisions that apply across all sections (e.g., global brand consistency)
2. **Section-level** — decisions scoped to one section (e.g., section-specific layout)
3. **Element-level** — per-element settings (e.g., this specific heading's text, this button's color)

Each scope has its own populator ABC (`TemplateLevelPopulator`, `SectionLevelPopulator`, `ModulePopulator`). Template-level runs first, and its outputs can influence section-level, which can influence element-level.

### StatusOr error handling

The pipeline uses `StatusOr[T]` throughout instead of exceptions. Every stage returns either a value or an error, and callers decide how to handle failures. This prevents a single bad section from crashing population of an entire template.

## Key components

| Component | What it does |
|-----------|-------------|
| `db/` | MongoDB connectivity (async motor + sync pymongo). Fetches sections, schemas, metadata, codeblocks from the section repository. |
| `parsers/` | Converts raw MongoDB documents into typed `ProdSectionDocuments` — the input to everything downstream. |
| `builders/` | Orchestrates fetch → parse → build template versions. Also builds `CodeDependencies` (schemas, element properties) and `DataDependencies` (brand palette, fonts, media metadata) for autopopulation. |
| `autopopulation/` | The core pipeline: module splitter, context builder, registry, populators (template/section/element scope), and module merger. |
| `models/` | All typed data structures: `AutopopulationModuleTypes` enum, `AgentsTemplateContext`, `SectionAndBlockSettings`, element property models. Hub of the codebase — imported everywhere. |
| `ipsum_lorem_agents/` | Default/placeholder content generation. Brand palette builder, font utilities, HTML content generators. Used when no external agent output is available. |
| `code_generator/` | Shopify Liquid/CSS/JS/schema generation and element property ingestion from Google Sheets. |

## External services

| Service | Purpose | Config |
|---------|---------|--------|
| MongoDB | Section repository: sections, schemas, metadata, codeblocks, element properties | `MONGO_URI` |
| AWS S3 | Upload compiled CSS/JS assets and font files with checksum deduplication | `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `S3_BUCKET_NAME` |
| Google Sheets | Ingest element-level property metadata into MongoDB (one-time setup) | `GOOGLE_APPLICATION_CREDENTIALS` |
| Google Fonts | Download font files for brand palette generation | HTTP (no auth) |

## MongoDB collections

Database: `section_repo_prod`

| Collection | Contents |
|-----------|---------|
| `sections` | Section documents — the developer-written section definitions |
| `section_metadata` | Per-section metadata (categories, tags, labels) |
| `section_schemas` | Schema versions defining configurable fields per section |
| `section_codeblocks` | Liquid/CSS/JS code artifacts per section |
| `element_level_properties` | Property metadata classifying each field by module type |
| `s3_asset_checksums` | Checksum index for S3 upload deduplication |
