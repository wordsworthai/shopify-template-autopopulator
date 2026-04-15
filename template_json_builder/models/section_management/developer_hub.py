"""
Developer Hub dataclasses for production sections.
"""
from dataclasses import dataclass, field, asdict
from typing import List, Optional
from bson import ObjectId


@dataclass
class DeveloperSection:
    """
    Section model for section_repo_prod (SECTION_REPO_PROD_DB).
    Union of all section fields used by template_json_builder and section_repository.
    See docs/metadata-and-section-fields.md.
    """
    _id: ObjectId
    code_instance_id: Optional[ObjectId] = None  # template_json_builder: fetch code_block
    schema_instance_id: Optional[ObjectId] = None  # template_json_builder: fetch section_schema
    status: Optional[str] = None
    tag: Optional[str] = None
    semantic_tags: List[str] = field(default_factory=list)
    section_l0: Optional[str] = None
    section_l1: Optional[str] = None
    section_label: Optional[str] = None
    desktop_image_url: Optional[str] = None
    mobile_image_url: Optional[str] = None

    def to_dict(self):
        return asdict(self)


@dataclass
class CodeBlock:
    _id: ObjectId
    section_instance_id: ObjectId
    task_id: ObjectId
    boilerplate_code: dict
    versions: List[dict] = field(default_factory=list)

    def to_dict(self):
        return asdict(self)


@dataclass
class SectionSchema:
    _id: ObjectId
    section_instance_id: ObjectId
    task_id: ObjectId
    versions: List[dict] = field(default_factory=list)
    custom_fields: Optional[List[dict]] = field(default_factory=list)
    element_styles: Optional[dict] = field(default_factory=dict)
    metadata: Optional[dict] = field(default_factory=dict)

    def to_dict(self):
        return asdict(self)
