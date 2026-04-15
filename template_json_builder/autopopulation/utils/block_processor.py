"""
Block processing utilities for extracting block counts and order from template JSON.
"""

from typing import Dict, List, Tuple
from collections import defaultdict
from template_json_builder.models.autopop_dataclasses.section_autopopulation import BlockAddress


def extract_block_info(template_json: dict) -> Tuple[Dict[str, int], List[BlockAddress]]:
    """
    Extract block counts and order from template JSON.
    
    Args:
        template_json: Template JSON with block_order and blocks
        
    Returns:
        Tuple of (block_type_to_count_mapping, block_order)
    """
    # New structure: template_json has block_order and blocks directly
    block_order_list = template_json.get("block_order", [])
    blocks_dict = template_json.get("blocks", {})
    
    if not block_order_list:
        return {}, []
    
    block_counts = defaultdict(int)
    block_order = []
    block_type_index_counter = defaultdict(int)
    
    # Process blocks in the order specified by block_order
    for block_id in block_order_list:
        block = blocks_dict.get(block_id)
        if not block or not isinstance(block, dict):
            continue
            
        block_type = block.get("type")
        if not block_type:
            continue
            
        block_index = block_type_index_counter[block_type]
        block_type_index_counter[block_type] += 1
        
        block_counts[block_type] = block_type_index_counter[block_type]
        block_order.append(BlockAddress(
            block_type=block_type, 
            block_index=block_index,
            block_id=block_id
        ))
    
    return dict(block_counts), block_order


def extract_block_info_expanded(template_json: dict) -> Tuple[Dict[str, int], List[BlockAddress]]:
    """
    Extract block counts and order from expanded format template JSON.
    
    Args:
        template_json: Expanded format template JSON with blocks as list
        
    Returns:
        Tuple of (block_type_to_count_mapping, block_order)
    """
    # Expanded format: blocks is a list, not a dict
    blocks_list = template_json.get("blocks", [])
    
    if not blocks_list:
        return {}, []
    
    block_counts = defaultdict(int)
    block_order = []
    block_type_index_counter = defaultdict(int)
    
    # Process blocks in list order (order matters in expanded format)
    for block in blocks_list:
        block_type = block.get("type")
        if not block_type:
            continue
            
        # Get block ID from expanded format
        block_id = block.get("id")
        if not block_id:
            continue
            
        block_index = block_type_index_counter[block_type]
        block_type_index_counter[block_type] += 1
        
        block_counts[block_type] = block_type_index_counter[block_type]
        block_order.append(BlockAddress(
            block_type=block_type, 
            block_index=block_index,
            block_id=block_id
        ))
    
    return dict(block_counts), block_order
