import random
from typing import Optional

# Base corpus (short + longer sentences to mix variety)
_LOREM_SENTENCES = [
    "Lorem ipsum dolor sit amet, consectetur adipiscing elit.",
    "Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua.",
    "Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris nisi ut aliquip ex ea commodo consequat.",
    "Duis aute irure dolor in reprehenderit in voluptate velit esse cillum dolore eu fugiat nulla pariatur.",
    "Excepteur sint occaecat cupidatat non proident, sunt in culpa qui officia deserunt mollit anim id est laborum.",
    "Curabitur non nulla sit amet nisl tempus convallis quis ac lectus.",
    "Praesent sapien massa, convallis a pellentesque nec, egestas non nisi.",
    "Vestibulum ac diam sit amet quam vehicula elementum sed sit amet dui.",
    "Mauris blandit aliquet elit, eget tincidunt nibh pulvinar a.",
    "Quisque velit nisi, pretium ut lacinia in, elementum id enim.",
]

def _finalize_text(s: str, max_chars: Optional[int]) -> str:
    s = s.strip()
    if not s:
        return s
    # Ensure sentence-ending punctuation if room allows
    if s[-1] not in ".?!":
        if max_chars is None or len(s) + 1 <= max_chars:
            s += "."
    return s

def generate_lorem(
    max_words: Optional[int] = None,
    max_chars: Optional[int] = None,
    seed: Optional[int] = None,
) -> str:
    """
    Generate lorem ipsum text that satisfies the given upper bounds.
    - If both are provided, the output will not exceed either constraint.
    - Tries to fill as much as possible without breaking words.
    """
    if max_words is None and max_chars is None:
        raise ValueError("Provide max_words and/or max_chars")

    rng = random.Random(seed)
    sentences = _LOREM_SENTENCES[:]  # copy
    rng.shuffle(sentences)

    tokens = []
    i = 0
    # Greedily add tokens while staying within constraints
    while True:
        sentence = sentences[i % len(sentences)]
        i += 1
        for tok in sentence.split():
            candidate_tokens = tokens + [tok]
            candidate_text = " ".join(candidate_tokens)

            # Would we exceed either limit?
            too_many_words = (max_words is not None and len(candidate_tokens) > max_words)
            too_many_chars = (max_chars is not None and len(candidate_text) > max_chars)

            if too_many_words or too_many_chars:
                out = " ".join(tokens)
                if out:
                    return _finalize_text(out, max_chars)
                # Fallback for ultra-tight char limits: trim inside the first sentence
                if max_chars is not None:
                    safe = sentence[: max(0, max_chars)].rstrip()
                    # avoid cutting mid-word if possible
                    cut = safe.rfind(" ")
                    if cut >= 0:
                        safe = safe[:cut]
                    return _finalize_text(safe, max_chars)
                return ""  # nothing fits

            tokens = candidate_tokens

        # If no explicit limits remain, guard against runaway loops
        if len(tokens) > 1000:
            break

    return _finalize_text(" ".join(tokens), max_chars)
