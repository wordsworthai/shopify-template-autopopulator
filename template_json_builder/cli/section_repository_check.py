"""
Exercise `template_json_builder.db.section_repository` against section_repo_prod
(SECTION_REPO_PROD_DB). Replaces section_repository_test.ipynb.

**Prerequisites:** For a fresh DB, run the slim migration first (see README).

  poetry run section-repository-check
  MONGO_URI=mongodb://localhost:27020/ poetry run section-repository-check
  poetry run section-repository-check --dry-run
"""

from __future__ import annotations

import argparse
import asyncio
import os

from template_json_builder.db.connection import get_async_mongo_client_from_uri
from template_json_builder.db import (
    SECTION_REPO_PROD_DB,
    fetch_sections_with_metadata,
    get_distinct_statuses,
    get_distinct_tags,
    get_sections_by_l0,
    get_unique_l0_categories,
)


async def _run(mongo_uri: str) -> None:
    client = get_async_mongo_client_from_uri(mongo_uri)
    try:
        db = client[SECTION_REPO_PROD_DB]

        sections = await fetch_sections_with_metadata(db=db)
        print(f"1. Fetched {len(sections)} sections with metadata")
        if sections:
            print("   Sample section keys:", list(sections[0].keys())[:15])

        l0_categories = await get_unique_l0_categories(db=db)
        print(f"2. Found {len(l0_categories)} L0 categories")
        for cat in l0_categories[:10]:
            print(f"   {cat.get('name')}: {cat.get('count')} sections")

        l0_category = l0_categories[0]["name"] if l0_categories else "banner"
        sections_by_l0 = await get_sections_by_l0(db=db, l0_category=l0_category)
        print(f"3. Sections for L0={l0_category!r}: {len(sections_by_l0)}")
        if sections_by_l0:
            print(f"   Sample: {sections_by_l0[0]}")

        tags = await get_distinct_tags(db=db)
        if len(tags) > 20:
            print(f"4. Distinct tags (first 20): {tags[:20]}...")
        else:
            print(f"4. Distinct tags: {tags}")

        statuses = await get_distinct_statuses(db=db)
        print(f"5. Distinct statuses: {statuses}")
    finally:
        client.close()


async def _async_main() -> None:
    parser = argparse.ArgumentParser(
        description="Run section repository queries against SECTION_REPO_PROD_DB."
    )
    parser.add_argument(
        "--mongo-uri",
        default=os.environ.get("MONGO_URI", "mongodb://localhost:27020/"),
        help="MongoDB URI (default: $MONGO_URI or local 27020)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Load imports only; do not connect to MongoDB.",
    )
    args = parser.parse_args()

    if args.dry_run:
        return

    await _run(args.mongo_uri)


def main() -> None:
    asyncio.run(_async_main())


if __name__ == "__main__":
    main()
