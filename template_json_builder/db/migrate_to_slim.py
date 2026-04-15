"""
Migration script to populate the slim database from the full production database.

IMPORTANT: This script is read-only on the source database. It only READS from
developer_hub_prod (or source_db_name) and WRITES to section_repo_prod (SECTION_REPO_PROD_DB).
The source database is never modified; it remains the source of truth.

Creates section_repo_prod with:
- sections (DeveloperSection fields only)
- section_metadata (SectionMetadata fields only)
- section_codeblocks (full copy)
- section_schemas (full copy)
"""
import logging
from typing import Dict, Any, Optional

from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.errors import PyMongoError

from template_json_builder.db.queries import (
    DEVELOPER_HUB_PROD_SLIM_DB,
    DEVELOPER_HUB_PROD_SECTIONS_COLLECTION,
    DEVELOPER_HUB_PROD_METADATA_COLLECTION,
    DEVELOPER_HUB_PROD_CODEBLOCKS_COLLECTION,
    DEVELOPER_HUB_PROD_SECTION_SCHEMAS_COLLECTION,
    SECTION_REPO_SECTIONS_COLLECTION,
    SECTION_REPO_SECTION_METADATA_COLLECTION,
    SECTION_REPO_SECTION_CODEBLOCKS_COLLECTION,
    SECTION_REPO_SECTION_SCHEMAS_COLLECTION,
)
from template_json_builder.models.section_management import SectionMetadata

logger = logging.getLogger(__name__)

# DeveloperSection fields to extract from section doc
SECTION_SLIM_FIELDS = [
    "_id",
    "code_instance_id",
    "schema_instance_id",
    "status",
    "tag",
    "semantic_tags",
    "section_l0",
    "section_l1",
    "section_label",
    "desktop_image_url",
    "mobile_image_url",
]


def _section_to_slim_doc(section_doc: Dict[str, Any]) -> Dict[str, Any]:
    """Extract DeveloperSection fields from a full section document."""
    return {k: section_doc.get(k) for k in SECTION_SLIM_FIELDS if k in section_doc}


def _metadata_to_slim_doc(metadata_doc: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Extract SectionMetadata fields from a full metadata document."""
    try:
        slim = SectionMetadata.model_validate(metadata_doc).model_dump()
    except Exception:
        return None
    # Don't copy deprecated section_info; use sections collection for those fields
    slim.pop("section_info", None)
    # Preserve _id for MongoDB (join key)
    return {"_id": metadata_doc["_id"], **slim}


async def run_migrate_to_slim_db(
    mongo_uri: str,
    source_db_name: str = "developer_hub_prod",
    drop_existing: bool = False,
) -> None:
    """
    Migrate full production database to slim database.

    Source database is read-only. Only the target (section_repo_prod) is
    modified. The source remains the source of truth.

    Args:
        mongo_uri: MongoDB connection URI
        source_db_name: Source database name (default: developer_hub_prod) - read-only
        drop_existing: If True, drop target collections before migrating
    """
    client = AsyncIOMotorClient(mongo_uri)
    try:
        source_db = client[source_db_name]  # Read-only; never modified
        target_db = client[DEVELOPER_HUB_PROD_SLIM_DB]  # Only target is written to

        logger.info(
            "Migration: reading from %s (read-only), writing to %s",
            source_db_name,
            DEVELOPER_HUB_PROD_SLIM_DB,
        )

        if drop_existing:
            for coll_name in [
                SECTION_REPO_SECTIONS_COLLECTION,
                SECTION_REPO_SECTION_METADATA_COLLECTION,
                SECTION_REPO_SECTION_CODEBLOCKS_COLLECTION,
                SECTION_REPO_SECTION_SCHEMAS_COLLECTION,
            ]:
                await target_db[coll_name].drop()
                logger.info("Dropped collection: %s", coll_name)

        # 1. Copy codeblocks as-is
        codeblocks_src = source_db[DEVELOPER_HUB_PROD_CODEBLOCKS_COLLECTION]
        codeblocks_dst = target_db[SECTION_REPO_SECTION_CODEBLOCKS_COLLECTION]
        count = 0
        async for doc in codeblocks_src.find():
            await codeblocks_dst.replace_one({"_id": doc["_id"]}, doc, upsert=True)
            count += 1
        logger.info("Copied %d codeblocks", count)

        # 2. Copy section_schemas as-is
        schemas_src = source_db[DEVELOPER_HUB_PROD_SECTION_SCHEMAS_COLLECTION]
        schemas_dst = target_db[SECTION_REPO_SECTION_SCHEMAS_COLLECTION]
        count = 0
        async for doc in schemas_src.find():
            await schemas_dst.replace_one({"_id": doc["_id"]}, doc, upsert=True)
            count += 1
        logger.info("Copied %d section_schemas", count)

        # 3. Migrate metadata and sections (iterate metadata as driver)
        metadata_src = source_db[DEVELOPER_HUB_PROD_METADATA_COLLECTION]
        metadata_dst = target_db[SECTION_REPO_SECTION_METADATA_COLLECTION]
        sections_src = source_db[DEVELOPER_HUB_PROD_SECTIONS_COLLECTION]
        sections_dst = target_db[SECTION_REPO_SECTIONS_COLLECTION]

        metadata_count = 0
        sections_count = 0
        skipped = 0

        async for metadata_doc in metadata_src.find():
            section_doc = await sections_src.find_one({"_id": metadata_doc["_id"]})
            if not section_doc:
                logger.warning("Missing section for metadata _id=%s, skipping", metadata_doc["_id"])
                skipped += 1
                continue

            # Build and insert slim metadata
            slim_metadata = _metadata_to_slim_doc(metadata_doc)
            if not slim_metadata:
                logger.warning(
                    "Failed to validate metadata _id=%s, skipping", metadata_doc["_id"]
                )
                skipped += 1
                continue
            await metadata_dst.replace_one(
                {"_id": slim_metadata["_id"]}, slim_metadata, upsert=True
            )
            metadata_count += 1

            # Build and insert slim section
            slim_section = _section_to_slim_doc(section_doc)
            await sections_dst.replace_one(
                {"_id": slim_section["_id"]}, slim_section, upsert=True
            )
            sections_count += 1

        logger.info(
            "Migrated %d metadata docs and %d section docs (skipped %d)",
            metadata_count,
            sections_count,
            skipped,
        )

    except PyMongoError as e:
        logger.error("Migration failed: %s", e)
        raise
    finally:
        client.close()
