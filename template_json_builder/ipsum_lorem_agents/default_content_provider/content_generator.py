from typing import List, Optional, Dict, Any
import hashlib
import random
from template_json_builder.models.autopop_dataclasses.prompt_spec.prompt_dataclasses import ContentAgentInputModel, ContentAgentOutputModel, ContentAgentTextEntry
from template_json_builder.ipsum_lorem_agents.default_content_provider.generator_utils import text_builder


# ----- content generator. -----
def _stable_seed(*parts: str) -> int:
    h = hashlib.sha256("||".join(parts).encode("utf-8")).hexdigest()
    return int(h[:8], 16)  # 32-bit-ish


def build_content_from_lorem(
    inp: ContentAgentInputModel,
    *,
    per_element_max_chars: Optional[Dict[str, int]] = None,
    global_max_chars: Optional[int] = None,
    base_seed: Optional[int] = None,
    vary_lengths: bool = False,
    variation_config: Optional[Dict[str, Any]] = None,
) -> ContentAgentOutputModel:
    """
    Generates ContentAgentOutputModel by filling each element with lorem text that respects
    element-specific max_word_count and optional max_chars (per-element or global).
    Uses a stable per-element seed derived from section + element ids for reproducibility.
    """
    mappings: List[ContentAgentTextEntry] = []
    for el in inp.element_info:
        max_words = max(0, el.max_word_count)
        max_chars = None
        if per_element_max_chars and el.element_id in per_element_max_chars:
            max_chars = per_element_max_chars[el.element_id]
        elif global_max_chars is not None:
            max_chars = global_max_chars

        # build a deterministic seed from inputs + optional base_seed
        seed_parts = [
            inp.section_info.section_id,
            inp.section_info.section_l0,
            inp.section_info.section_l1,
            inp.data_context,
            el.element_id,
            el.block_type,
            str(el.block_index),
            str(base_seed or 0),
        ]
        seed = _stable_seed(*seed_parts)

        # If both max_words is 0 (or not set) and max_chars is None, sample random max_words from 4-10
        final_max_words = max_words
        final_max_chars = max_chars
        
        if not max_words and max_chars is None:
            final_max_words = random.randint(4, 10)

        # if variation requested, vary both word/char caps using centralized profile config
        # precedence: variation_config -> vary_lengths flag
        use_variation = bool(variation_config and variation_config.get("enabled")) or vary_lengths
        if use_variation:
            assert False
        
        text = text_builder.generate_lorem(
            max_words=final_max_words, 
            max_chars=final_max_chars, 
            seed=seed
        )

        mappings.append(
            ContentAgentTextEntry(
                element_id=el.element_id,
                block_type=el.block_type,
                block_index=el.block_index,
                text=text,
            )
        )
    return ContentAgentOutputModel(mappings=mappings)
