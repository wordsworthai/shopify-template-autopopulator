"""
Section repository queries for batch section+metadata lookups.

Used by SectionRepositoryService and other consumers that need to filter sections
and join with metadata via MongoDB aggregation.
"""
from template_json_builder.db.section_repository.core import DEFAULT_QUERY_FILTER
from template_json_builder.db.section_repository.sections_with_metadata import (
    fetch_sections_with_metadata,
    fetch_sections_with_metadata_sync,
)
from template_json_builder.db.section_repository.categories import (
    get_unique_l0_categories,
    get_unique_l0_categories_sync,
    get_sections_by_l0,
    get_sections_by_l0_sync,
)
from template_json_builder.db.section_repository.distinct import (
    get_distinct_tags,
    get_distinct_tags_sync,
    get_distinct_statuses,
    get_distinct_statuses_sync,
    get_distinct_semantic_tags,
    get_distinct_semantic_tags_sync,
)
from template_json_builder.db.section_repository.updates import (
    update_section_status,
    update_section_status_sync,
    update_section_semantic_tags,
    update_section_semantic_tags_sync,
)
from template_json_builder.db.section_repository.developer_section import (
    get_developer_section_by_id,
    get_developer_section_by_id_sync,
)

__all__ = [
    "DEFAULT_QUERY_FILTER",
    "fetch_sections_with_metadata",
    "fetch_sections_with_metadata_sync",
    "get_unique_l0_categories",
    "get_unique_l0_categories_sync",
    "get_sections_by_l0",
    "get_sections_by_l0_sync",
    "get_distinct_tags",
    "get_distinct_tags_sync",
    "get_distinct_statuses",
    "get_distinct_statuses_sync",
    "get_distinct_semantic_tags",
    "get_distinct_semantic_tags_sync",
    "update_section_status",
    "update_section_status_sync",
    "update_section_semantic_tags",
    "update_section_semantic_tags_sync",
    "get_developer_section_by_id",
    "get_developer_section_by_id_sync",
]
