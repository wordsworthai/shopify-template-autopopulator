from typing import List
from typing import Dict
from template_json_builder.models.autopop_dataclasses.prompt_spec.brand_palette import TextRole
from template_json_builder.models.autopop_dataclasses.prompt_spec.prompt_dataclasses import SectionElementSemanticNameInferenceInputModel, SectionElementSemanticNameInferenceOutputModel, SectionElementSemanticNameInferenceMapping


# ---------------- Inference implementation ----------------
NON_PRODUCT_ROLE_ORDER = [
    TextRole.MAIN_HEADING,
    TextRole.SECTION_HEADING,
    TextRole.SUBHEADING,
    TextRole.BODY_TEXT,
    TextRole.AUX_TEXT,
]

def _largest_gap_buckets(sorted_sizes_desc: List[int], k: int) -> List[List[int]]:
    """
    Split unique sizes into up to k buckets by cutting at the (k-1) largest gaps.
    Returns a list of buckets (each is a list of sizes), in descending order.
    """
    uniq = sorted(set(sorted_sizes_desc), reverse=True)
    if len(uniq) <= k:
        return [[s] for s in uniq]
    # compute gaps between consecutive sizes
    gaps = [(i, uniq[i] - uniq[i+1]) for i in range(len(uniq)-1)]
    # pick (k-1) largest gaps
    gaps_sorted = sorted(gaps, key=lambda x: x[1], reverse=True)[:k-1]
    cut_idxs = sorted([i for i,_ in gaps_sorted])
    # build buckets
    buckets = []
    start = 0
    for cut in cut_idxs:
        buckets.append(uniq[start:cut+1])
        start = cut+1
    buckets.append(uniq[start:])
    return buckets


def _assign_roles_by_buckets(buckets_desc: List[List[int]]) -> Dict[int, TextRole]:
    """
    Map each font size to a TextRole. Largest bucket -> MAIN_HEADING, then SECTION_HEADING, ...
    If fewer than 5 buckets, map as many as available following order; the last bucket maps to AUX_TEXT if >4.
    """
    size_to_role: Dict[int, TextRole] = {}
    for idx, bucket in enumerate(buckets_desc):
        role = NON_PRODUCT_ROLE_ORDER[idx] if idx < len(NON_PRODUCT_ROLE_ORDER) else NON_PRODUCT_ROLE_ORDER[-1]
        for s in bucket:
            size_to_role[s] = role
    # Special-case: if there is only a single unique size, treat it as BODY_TEXT (more realistic default)
    if len(buckets_desc) == 1:
        for s in buckets_desc[0]:
            size_to_role[s] = TextRole.BODY_TEXT
    return size_to_role


def infer_semantic_names(
    inp: SectionElementSemanticNameInferenceInputModel,
    max_buckets: int = 5,
) -> SectionElementSemanticNameInferenceOutputModel:
    """
    Buckets font sizes (descending) into up to max_buckets groups by the largest gaps,
    then maps groups to non-product TextRoles (largest -> MAIN_HEADING, then SECTION_HEADING, SUBHEADING, BODY_TEXT, AUX_TEXT).
    Elements sharing the same font size receive the same semantic role.
    """
    sizes = [e.reference_font_size for e in inp.section_info if isinstance(e.reference_font_size, int)]
    if not sizes:
        return SectionElementSemanticNameInferenceOutputModel(mappings=[])

    uniq_sorted_desc = sorted(set(sizes), reverse=True)
    buckets = _largest_gap_buckets(uniq_sorted_desc, max_buckets)
    size_to_role = _assign_roles_by_buckets(buckets)

    mappings: List[SectionElementSemanticNameInferenceMapping] = []
    for e in inp.section_info:
        role = size_to_role.get(e.reference_font_size, TextRole.BODY_TEXT)
        mappings.append(
            SectionElementSemanticNameInferenceMapping(
                section_id=e.section_id,
                element_id=e.element_id,
                block_type=e.block_type,
                semantic_name=role,
            )
        )
    return SectionElementSemanticNameInferenceOutputModel(mappings=mappings)
