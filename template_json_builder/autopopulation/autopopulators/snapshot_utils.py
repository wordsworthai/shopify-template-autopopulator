#!/usr/bin/env python3
"""
Snapshot utilities for autopopulation workflows.

This module provides utilities for creating and managing snapshots
in autopopulation workflows, including semantic element graph workflows.
"""

from typing import Dict, Any, Optional
from template_json_builder.autopopulation.autopopulators.graph_state import Snapshot

# Snapshot labels for semantic element graph workflow
SEMANTIC_ELEMENT_SNAPSHOT_LABELS = {
    "RECREATE_POPULATION_COMPLETE": "SE1_recreate_population_complete",
    "BRAND_PACK_CREATION_COMPLETE": "SE2_brand_pack_creation_complete",
}


def create_semantic_element_snapshot(
    label_key: str,
    template_json: Dict[str, Any],
    custom_css: Optional[str] = None,
    summary: Optional[Dict[str, Any]] = None
) -> Snapshot:
    """
    Create a snapshot for the semantic element graph workflow.
    
    Args:
        label_key: Key from SEMANTIC_ELEMENT_SNAPSHOT_LABELS
        template_json: The template JSON to snapshot
        custom_css: Custom CSS generated for this template
        summary: Optional summary information
        
    Returns:
        Snapshot object with the specified data
    """
    if label_key not in SEMANTIC_ELEMENT_SNAPSHOT_LABELS:
        raise ValueError(f"Unknown snapshot label key: {label_key}")
    
    stage_key = "START"
    if label_key == "RECREATE_POPULATION_COMPLETE":
        stage_key = "START"
    elif label_key == "BRAND_PACK_CREATION_COMPLETE":
        stage_key = "FINAL_APPLY"

    return Snapshot(
        label=SEMANTIC_ELEMENT_SNAPSHOT_LABELS[label_key],
        stage=stage_key,  # Keep label and stage same for semantic element snapshots.
        template_json=template_json,
        custom_css=custom_css,
        summary=summary or {}
    )


def create_snapshot(
    label: str,
    stage: str,
    autopopulation_result: Dict[str, Any],
    strategy: str = "RECREATE_POPULATION"
) -> Snapshot:
    """
    Create a generic snapshot for any workflow stage.
    
    Args:
        label: Snapshot label (e.g., "T0_start", "T1_process", etc.)
        stage: Stage key (e.g., "START", "PROCESS", "FINAL_APPLY", etc.)
        autopopulation_result: The complete autopopulation result dictionary
        strategy: The autopopulation strategy used (default: "RECREATE_POPULATION")
        
    Returns:
        Snapshot object with the specified data
    """
    return Snapshot(
        label=label,
        stage=stage,
        template_json=autopopulation_result["template_json"],
        custom_css=autopopulation_result.get("custom_css"),
        summary={
            "strategy": strategy,
            "sections_processed": autopopulation_result["metadata"]["sections_processed"],
            "sections_autopopulated": autopopulation_result["metadata"]["sections_autopopulated"],
            "template_keys": autopopulation_result["metadata"]["template_keys"]
        }
    )
