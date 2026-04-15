"""
Core section repository utilities: constants, pipeline builders, collection access.

Shared infrastructure used by other section_repository query modules.
"""
from typing import Dict, Any, Optional, List, Union
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.database import Database

from template_json_builder.db.queries import (
    SECTION_REPO_SECTIONS_COLLECTION,
    SECTION_REPO_SECTION_METADATA_COLLECTION,
)

DEFAULT_QUERY_FILTER: Dict[str, Any] = {"status": "ACTIVE"}


def _build_sections_with_metadata_pipeline(
    query_filter: Dict[str, Any],
    require_section_layout_description: bool,
    project_metadata: bool = True,
    add_merged_fields: bool = True,
    extra_match_after_add_fields: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """Build aggregation pipeline for sections + metadata join."""
    pipeline = [
        {"$match": query_filter},
        {
            "$lookup": {
                "from": SECTION_REPO_SECTION_METADATA_COLLECTION,
                "localField": "_id",
                "foreignField": "_id",
                "as": "metadata",
            }
        },
        {
            "$unwind": {
                "path": "$metadata",
                "preserveNullAndEmptyArrays": False,
            }
        },
    ]

    if require_section_layout_description:
        pipeline.append({
            "$match": {
                "metadata.section_ai_signals.section_layout_description": {
                    "$exists": True,
                    "$ne": None,
                    "$ne": "",
                }
            }
        })

    if add_merged_fields:
        pipeline.append({
            "$addFields": {
                "section_layout_description": "$metadata.section_ai_signals.section_layout_description",
                "content_description": "$metadata.section_ai_signals.content_description",
                "styling_description": "$metadata.section_ai_signals.styling_description",
                "section_l0": "$section_l0",
                "section_l1": "$section_l1",
                "section_label": "$section_label",
                "metadata_id": "$metadata._id",
                "original_section_id": "$metadata.original_section_id",
            }
        })
        if extra_match_after_add_fields:
            pipeline.append({"$match": extra_match_after_add_fields})

    if project_metadata:
        pipeline.append({"$project": {"metadata": 0}})

    return pipeline


def _get_sections_collection(db: Union[Database, AsyncIOMotorDatabase]):
    """Get sections collection from db."""
    return db[SECTION_REPO_SECTIONS_COLLECTION]
