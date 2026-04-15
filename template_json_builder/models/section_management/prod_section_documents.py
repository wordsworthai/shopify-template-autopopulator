"""
Production section documents container dataclass.
"""
from dataclasses import dataclass
from template_json_builder.models.section_management.developer_hub import (
    DeveloperSection,
    CodeBlock,
    SectionSchema,
)
from template_json_builder.models.section_management.section_metadata import SectionMetadata


@dataclass
class ProdSectionDocuments:
    """
    Container for production section documents from section_repo_prod (SECTION_REPO_PROD_DB).
    """
    developer_section: DeveloperSection
    code_block: CodeBlock
    section_schema: SectionSchema
    section_metadata: SectionMetadata
    original_section_id: str  # Original section_id before creating new prod section
