"""
Parser for production section documents.
Converts raw MongoDB documents into ProdSectionDocuments dataclass.
"""
from typing import Optional
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from template_json_builder.models.section_management import (
    ProdSectionDocuments,
    DeveloperSection,
    CodeBlock,
    SectionSchema,
    SectionMetadata,
)
from template_json_builder.db.queries import fetch_prod_section_documents


def _convert_objectid_str_to_objectid(value: any) -> any:
    """
    Recursively convert string ObjectIds to ObjectId objects in a dictionary.
    Handles nested dictionaries and lists.
    """
    if isinstance(value, dict):
        result = {}
        for k, v in value.items():
            if k == "_id" or k.endswith("_id") or k.endswith("refs"):
                if isinstance(v, str):
                    try:
                        result[k] = ObjectId(v)
                    except Exception:
                        result[k] = v
                elif isinstance(v, list):
                    result[k] = [
                        ObjectId(item) if isinstance(item, str) and len(item) == 24 else item
                        for item in v
                    ]
                else:
                    result[k] = _convert_objectid_str_to_objectid(v)
            else:
                result[k] = _convert_objectid_str_to_objectid(v)
        return result
    elif isinstance(value, list):
        return [_convert_objectid_str_to_objectid(item) for item in value]
    else:
        return value


def parse_prod_section_documents(raw_docs: dict) -> ProdSectionDocuments:
    """
    Parse raw MongoDB documents from section_repo_prod (SECTION_REPO_PROD_DB) into ProdSectionDocuments.

    Use with fetch_prod_section_documents when db is SECTION_REPO_PROD_DB.
    """
    section_doc = _convert_objectid_str_to_objectid(raw_docs["developer_section"])
    codeblock_doc = _convert_objectid_str_to_objectid(raw_docs["code_block"])
    schema_doc = _convert_objectid_str_to_objectid(raw_docs["section_schema"])
    metadata_doc = raw_docs["section_metadata"]

    developer_section = DeveloperSection(
        _id=section_doc["_id"],
        code_instance_id=section_doc.get("code_instance_id"),
        schema_instance_id=section_doc.get("schema_instance_id"),
        status=section_doc.get("status"),
        tag=section_doc.get("tag"),
        semantic_tags=section_doc.get("semantic_tags") or [],
        section_l0=section_doc.get("section_l0"),
        section_l1=section_doc.get("section_l1"),
        section_label=section_doc.get("section_label"),
        desktop_image_url=section_doc.get("desktop_image_url"),
        mobile_image_url=section_doc.get("mobile_image_url"),
    )
    code_block = CodeBlock(**codeblock_doc)
    section_schema = SectionSchema(**schema_doc)
    section_metadata = SectionMetadata.model_validate(metadata_doc)

    return ProdSectionDocuments(
        developer_section=developer_section,
        code_block=code_block,
        section_schema=section_schema,
        section_metadata=section_metadata,
        original_section_id=raw_docs["original_section_id"],
    )


async def get_prod_section_documents(
    section_id: str,
    db: AsyncIOMotorDatabase,
) -> Optional[ProdSectionDocuments]:
    """
    Fetch and parse production section documents for a given section_id.

    Expects db to be SECTION_REPO_PROD_DB (e.g. mongo_client[SECTION_REPO_PROD_DB]).

    Returns:
        ProdSectionDocuments instance if found, None otherwise
    """
    raw_docs = await fetch_prod_section_documents(section_id=section_id, db=db)
    if not raw_docs:
        return None
    return parse_prod_section_documents(raw_docs)

