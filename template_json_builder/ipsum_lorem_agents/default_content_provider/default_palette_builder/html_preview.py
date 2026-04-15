from typing import Dict, Any, Optional
from uuid import uuid4
import re
from template_json_builder.models.autopop_dataclasses.prompt_spec.brand_palette import ButtonVariant, Device, BrandElementComputedStyle, TextRole, BrandPalette
from template_json_builder.ipsum_lorem_agents.default_content_provider.default_palette_builder.element_computed_styles_builder import make_default_button_exemplar, make_default_text_exemplar

# --- tiny utils --------------------------------------------------------------

def _split_hover(union: Dict[str, Any]) -> tuple[Dict[str, Any], Dict[str, Any]]:
    base, hov = {}, {}
    for k, v in union.items():
        if k.endswith(":hover"):
            hov[k[:-6]] = v  # strip ':hover'
        else:
            base[k] = v
    return base, hov

def _dict_to_css(props: Dict[str, Any]) -> str:
    return "".join(f"  {k}: {v};\n" for k, v in props.items())

def _inject_class(html: str, class_name: str) -> str:
    """
    Inserts/extends class on the first opening tag in `html`.
    Works for <tag ...> ... </tag> and self-closing tags.
    """
    m = re.match(r"\s*<([a-zA-Z0-9:-]+)([^>]*)>", html)
    if not m:
        return html
    start = m.group(0)
    rest = html[len(start):]

    # add or extend class=""
    if re.search(r'\sclass\s*=', start):
        # append to existing class (handles " or ')
        def _append(m2):
            quote = m2.group(1)
            val = m2.group(2)
            return f' class={quote}{val} {class_name}{quote}'
        new_start = re.sub(r'\sclass\s*=\s*([\'"])([^\'"]*)\1', _append, start, count=1)
    else:
        new_start = start[:-1] + f' class="{class_name}">'

    return new_start + rest

def _card(title: str, html: str) -> str:
    return f"""
      <div class="card">
        <div class="title">{title}</div>
        <div class="demo">{html}</div>
      </div>
    """

# --- main generator ----------------------------------------------------------

def generate_brand_palette_preview_html(
    *,
    palette: Optional[BrandPalette] = None,
    button_overrides: Optional[Dict[ButtonVariant, Dict[str, Dict[str, str]]]] = None,
    text_overrides: Optional[Dict[TextRole, Dict[str, str]]] = None,
    include_mobile: bool = True,
    output_path: Optional[str] = None,
) -> str:
    """
    Builds a single-page HTML preview for your base palette:
    - Creates exemplars for all ButtonVariant and TextRole (desktop [+ mobile if requested])
    - For each exemplar, converts all_computed_styles (union dict) into a CSS class
      with base properties and, for buttons, :hover rules.
    - Injects that class onto the exemplar.element and lays everything out in a grid.

    Returns the HTML string and optionally writes it to `output_path`.
    """
    # Collect exemplars
    items: list[tuple[str, BrandElementComputedStyle]] = []

    # Buttons
    for variant in ButtonVariant:
        # Desktop
        be = make_default_button_exemplar(
            variant,
            base_url="about:base-palette",
            device=Device.DESKTOP,
            overrides=(button_overrides or {}).get(variant),
        )
        items.append((f"Button · {variant.value} · Desktop", be))
        # Mobile
        if include_mobile:
            bm = make_default_button_exemplar(
                variant,
                base_url="about:base-palette",
                device=Device.MOBILE,
                overrides=(button_overrides or {}).get(variant),
            )
            items.append((f"Button · {variant.value} · Mobile", bm))

    # Text
    for role in TextRole:
        te = make_default_text_exemplar(
            role,
            palette,
            base_url="about:base-palette",
            device=Device.DESKTOP,
            overrides=(text_overrides or {}).get(role),
        )
        items.append((f"Text · {role.value} · Desktop", te))
        if include_mobile:
            tm = make_default_text_exemplar(
                role,
                palette,
                base_url="about:base-palette",
                device=Device.MOBILE,
                overrides=(text_overrides or {}).get(role),
            )
            items.append((f"Text · {role.value} · Mobile", tm))

    # Build CSS + HTML cards
    css_rules: list[str] = []
    cards: list[str] = []

    for title, exemplar in items:
        cls = f"wwai-{uuid4().hex[:8]}"
        base_props, hover_props = _split_hover(exemplar.all_computed_styles)

        # Base rule
        css_rules.append(f".{cls} {{\n{_dict_to_css(base_props)}}}")

        # Hover rule (if any)
        if hover_props:
            css_rules.append(f".{cls}:hover {{\n{_dict_to_css(hover_props)}}}")

        # Inject class into the element HTML
        demo_html = _inject_class(exemplar.element, cls)

        # Card
        cards.append(_card(title, demo_html))

    # Assemble final HTML
    css_content = "\n".join(css_rules)
    cards_content = "".join(cards)
    
    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1"/>
  <title>WWAI Brand Palette Preview</title>
  <style>
    :root {{ font-family: system-ui, -apple-system, Segoe UI, Roboto, Ubuntu, Cantarell, Noto Sans, Helvetica Neue, Arial, sans-serif; }}
    body {{ margin: 0; padding: 24px; background: #F7F7F9; color: #0B1220; }}
    h1 {{ margin: 0 0 16px; font-size: 20px; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 16px; }}
    .card {{ background: #FFF; border: 1px solid rgba(0,0,0,.06); border-radius: 12px; padding: 14px; box-shadow: 0 2px 10px rgba(0,0,0,.04); }}
    .title {{ font-size: 12px; color: #667085; margin-bottom: 12px; }}
    .demo {{ display: flex; align-items: center; justify-content: center; min-height: 64px; padding: 8px; }}
    button {{ cursor: pointer; }}
    /* Generated styles */
    {css_content}
  </style>
</head>
<body>
  <h1>WWAI Base Brand Palette · Preview</h1>
  <div class="grid">
    {cards_content}
  </div>
</body>
</html>
"""
    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html)
    return html
