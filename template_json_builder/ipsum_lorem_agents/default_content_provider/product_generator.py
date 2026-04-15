from typing import Dict, List, Any, Optional
import random

from template_json_builder.models.autopop_dataclasses.prompt_spec.prompt_dataclasses import (
    ProductAgentInputModel,
    ProductAgentOutputModel,
    ProductAgentOutputEntry
)
from template_json_builder.ipsum_lorem_agents.default_content_provider.generator_utils.product_builder import build_dummy_shopify_product


def autopopulate_products(
    inp: ProductAgentInputModel,
    *,
    product_handles: List[str] = None,
    default_options: Dict[str, List[str]] = None,
    default_base_price_cents: int = 1500,
    vendor: str = "Placeholder Vendor",
    vary_fields: bool = False,
    variation_config: Optional[Dict[str, Any]] = None,
) -> ProductAgentOutputModel:
    """
    Generate products for the given input model.
    
    Args:
        inp: ProductAgentInputModel with section info and element info
        product_handles: List of product handles to use. If None, generates handles from element IDs
        default_options: Default product options to use for all products
        default_base_price_cents: Default base price in cents
        vendor: Vendor name for all products
    
    Returns:
        ProductAgentOutputModel with generated product mappings
    """
    
    # Default product handles if not provided
    if product_handles is None:
        product_handles = [
            "health-potion-premium",
            "magic-scroll-ancient", 
            "enchanted-ring-gold",
            "mystical-crystal-blue",
            "potion-of-strength",
            "elixir-of-wisdom",
            "amulet-of-protection",
            "crystal-ball-mystical",
            "wand-of-power",
            "potion-of-invisibility"
        ]
    
    # Default options if not provided
    if default_options is None:
        default_options = {"Size": ["Small", "Medium", "Large"]}
    
    mappings = []
    # Run-scoped RNG so sampling varies per element by sequence, reproducible via global seed
    rng = None
    if variation_config and variation_config.get("enabled"):
        global_seed = ((variation_config.get("seed") or 0) ^ hash((variation_config.get("profile", "light"), "product"))) & 0xFFFFFFFF
        rng = random.Random(global_seed)
    
    for i, element in enumerate(inp.element_info):
        # Pick handle from the list (cycle through if we have more elements than handles)
        handle_index = i % len(product_handles)
        handle = product_handles[handle_index]
        
        # Use default options for all products and optionally apply profile-driven variation
        price_cents = default_base_price_cents
        opts = default_options
        img_size = (1200, 1200)
        vend = vendor
        use_variation = vary_fields or bool(variation_config and variation_config.get("enabled"))
        if use_variation:
            assert False, "Variation not supported."
        else:
            title_override = None

        product_json = build_dummy_shopify_product(
            handle=handle,
            base_price_cents=price_cents,
            options=opts,
            vendor=vend,
            image_size=img_size,
            title_override=title_override
        )
        
        mappings.append(
            ProductAgentOutputEntry(
                element_id=element.element_id,
                block_type=element.block_type,
                block_index=element.block_index,
                product_json=product_json,
            )
        )
    
    return ProductAgentOutputModel(mappings=mappings)
