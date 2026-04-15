# Template JSON Builder

## The problem

Shopify theme development is designed around **one developer, one theme, one store**. Scaling that model — dozens of developers, hundreds of landing pages, multiple client brands — becomes expensive and brittle.

Every new client means a new build. Every new campaign means touching code. The cost compounds fast.

## The model

A library of 200+ reusable sections, each written once by a developer. Every section has a **standardized schema** where the fields that vary across brands and campaigns — headlines, images, colors, CTAs — are defined as explicit open fields. Fields that are structural or fixed stay closed.

A **template JSON file** is the recipe: it picks which sections to use, in what order. The same sections can compose a homepage for a luxury brand or a product launch for a streetwear label — the code is identical, the content and brand identity are different.

The **pipeline marries two things**:
- **Brand identity** — palette, typography, tone, design constraints
- **Campaign context** — what this page is for, what it should say, what it's selling

The output is a fully populated Shopify template JSON where every open field is filled in correctly for that specific brand and campaign, ready to render.

**Write sections once. Reuse them for every client, every campaign.**

## What this repo does

This is the **autopopulation engine** — it sits between a section repository (MongoDB) and external AI agents (LangGraph):

1. **Section Repository** — Sections written by developers are stored in MongoDB with their schemas, metadata, and code artifacts. This repo fetches and parses them into typed structures. Sections are authored using a fixed vocabulary of element types with standardized, deterministically named schema fields — see [Code Generation](docs/code-generation.md) for how this works.

2. **Module Split + Context Building** — Each element's open fields are classified by type (`CONTENT_TEXT`, `CONTENT_IMAGE`, `CONTAINER_COLOR`, etc.) and packaged into structured context that LangGraph agents consume. Agents receive exactly what they need to fill in each field — nothing more.

3. **Agent Marriage + Merge** — Agent responses come back per module type. Populators apply them hierarchically (template → section → element) and the merger combines everything into the final `generated_settings` — a fully populated Shopify template JSON.

A new client onboards by selecting sections and supplying brand identity. No new code written.

The repo includes **mock agents** (`ipsum_lorem_agents`) so you can test the full pipeline end-to-end without a real LangGraph setup — they follow the same input/output contract as real agents.

## Quick start

```bash
poetry install
cp .env.example .env  # fill in MONGO_URI at minimum

# Smoke test (no database required)
poetry run template-json-builder-dev --dry-run

# Explore available sections in the repository
poetry run section-repository-check --mongo-uri "mongodb://localhost:27020/"

# Run the full pipeline (uses built-in sample sections + mock agents)
poetry run template-json-builder-dev --mongo-uri "mongodb://localhost:27020/"

# With specific sections
poetry run template-json-builder-dev --section-ids "id1,id2,id3"
```

## Configuration

All configuration is via environment variables (see [`.env.example`](.env.example)):

| Variable | Purpose |
|----------|---------|
| `MONGO_URI` | MongoDB connection string (or pass `--mongo-uri` to CLIs) |
| `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` | AWS credentials for S3 asset uploads (optional) |
| `S3_BUCKET_NAME` / `S3_BUCKET_REGION` | S3 bucket config (optional) |
| `GOOGLE_APPLICATION_CREDENTIALS` | Google service account JSON for Sheets ingestion (optional) |

## Requirements

- **Python 3.11+** with **Poetry**
- **MongoDB** with section repository data (for full runs)
- **AWS S3** (optional) — for CSS/JS asset uploads
- **Google Sheets** (optional) — for element property metadata ingestion

## Documentation

- [docs/architecture.md](docs/architecture.md) — core architecture choices and how the pipeline works
- [docs/usage.md](docs/usage.md) — CLI reference, library API, and configuration details
- [docs/code-generation.md](docs/code-generation.md) — how developer-written sections become pipeline-compatible artifacts

## License

[MIT](LICENSE)
