from typing import Dict, List, Tuple, Optional
from uuid import uuid4
import itertools
import re
import random

# --- helpers ----------------------------------------------------------

def _title_from_handle(handle: str) -> str:
    h = re.sub(r"[-_]+", " ", handle.strip())
    return re.sub(r"\s+", " ", h).strip().title() or "Untitled Product"

def _rand_id(prefix: int = 10**12, spread: int = 10**12) -> int:
    return prefix + random.randint(0, spread - 1)

def _aspect_ratio(w: int, h: int) -> float:
    return round(w / h, 6)

def _gid(kind: str, uid: Optional[str] = None) -> str:
    """Shopify GraphQL global ID helper."""
    return f"gid://shopify/{kind}/{uid or uuid4().hex}"

def _placeholder_image_dict(width: int, height: int, *, alt: str, text: Optional[str] = None) -> Dict:
    # Uses placehold.co so previews work locally
    query = f"?text={text}" if text else ""
    src = f"https://placehold.co/{width}x{height}.png{query}"
    return {
        "alt": alt,
        "aspect_ratio": _aspect_ratio(width, height),
        "height": height,
        "id": _gid("MediaImage"),     # <<< GID format required by template
        "src": src,
        "width": width,
    }

# --- core builder (prices in CENTS, GID media IDs) ---------------------

def build_dummy_shopify_product(
    handle: str,
    *,
    base_price_cents: int = 1500,           # e.g., 1500 = $15.00
    compare_at_pct: float = 1.20,           # e.g., 20% higher strikethrough
    image_size: Tuple[int, int] = (1200, 1200),
    vendor: str = "Placeholder Vendor",
    options: Optional[Dict[str, List[str]]] = None,  # e.g., {"Size": ["Small","Medium","Large"]}
    title_override: Optional[str] = None,
) -> Dict:
    """
    Returns a minimal Shopify-like product dict:
      - images[], featured_image (image IDs in GID format)
      - media[], featured_media (image-type with GID id)
      - variants[] with prices in CENTS (ints)
      - product price_* & compare_at_* in CENTS (ints)
    """
    title = title_override or _title_from_handle(handle)
    w, h = image_size
    img = _placeholder_image_dict(w, h, alt=f"{title} image", text=f"{w}×{h}")
    images = [img]

    if not options:
        options = {"Size": ["Small", "Medium", "Large"]}

    option_names = list(options.keys())
    option_values_list = [options[name] for name in option_names]

    variants: List[Dict] = []
    prices: List[int] = []

    for combo in itertools.product(*option_values_list):
        # Small deterministic bumps so variants have different prices
        bump = sum(i * 100 for i, _ in enumerate(combo))  # +100 cents per position index
        price_cents = base_price_cents + bump
        compare_cents = int(round(price_cents * compare_at_pct))

        var_title = " / ".join(combo) if combo else "Default Title"
        variant: Dict = {
            "id": _rand_id(),                 # product variant id can remain numeric-ish
            "available": True,
            "title": var_title,
            "price": price_cents,             # cents (int)
            "compare_at_price": compare_cents,# cents (int)
            "featured_image": img,            # same placeholder image
        }
        for i, val in enumerate(combo[:3], start=1):
            variant[f"option{i}"] = val

        variants.append(variant)
        prices.append(price_cents)

    price_min = min(prices) if prices else base_price_cents
    price_max = max(prices) if prices else base_price_cents

    # featured_media with a MediaImage GID
    featured_media = {
        "id": _gid("MediaImage"),   # <<< GID format fixes your template error
        "media_type": "image",
        "preview_image": img,
        "alt": img["alt"],
    }

    # TODO: Fix and revert featured media.
    product: Dict = {
        "id": _rand_id(),
        "handle": handle,
        "title": title,
        "vendor": vendor,
        "description": f"<p>Placeholder description for {title}. Replace with real copy.</p>",
        "available": True,

        # imagery
        "images": images,           # image dicts now have GID ids
        "featured_image": img,
        "media": [featured_media],
        "featured_media": img,

        # variants
        "variants": variants,
        "variants_count": len(variants),

        # options
        "options": option_names,
        "options_with_values": [{"name": n, "values": options[n]} for n in option_names],

        # pricing in CENTS (ints)
        "price": price_min,
        "price_min": price_min,
        "price_max": price_max,
        "price_varies": price_min != price_max,
        "compare_at_price_min": int(round(price_min * compare_at_pct)),
        "compare_at_price_max": int(round(price_max * compare_at_pct)),
        "compare_at_price_varies": price_min != price_max,

        # misc
        "url": f"/products/{handle}",
        "tags": ["placeholder"],
        "template_suffix": "",
        "type": {},
        "collections": [],
        "created_at": None,
        "published_at": None,
        'selected_or_first_available_variant': variants[0]
    }

    return product
