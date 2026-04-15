from pathlib import Path

from template_json_builder.code_generator.html_element_builder import element_builder_utils
from template_json_builder.code_generator.html_element_builder import element_builder_constants
from template_json_builder.models.schema_and_code.generation import liquid_code_generation


def _load_main_html_snippet(asset_mapper=None) -> str:
    """
    Loads the 'main_html' snippet either from the asset_mapper (DB)
    or from the local filesystem under core_element_snippet_renders.
    """
    snippet_name = "main_html"

    # 1) Try asset mapper first
    if asset_mapper:
        content = asset_mapper.get_asset_content(snippet_name + ".liquid")
        if content is not None:
            return content

    # 2) Fallback to file system
    base_dir = Path(__file__).resolve().parent
    snippet_path = base_dir / "core_element_snippet_renders" / (snippet_name + ".liquid")
    if not snippet_path.exists():
        raise FileNotFoundError(f"Snippet file not found: {snippet_path}")

    return snippet_path.read_text(encoding="utf-8")


def _generate_html_liquid(
    embed_html_var: str,
    aria_label_var: str,
    class_attr: str,
    element_id: str,
    block_type: str | None,
    asset_mapper=None,
) -> liquid_code_generation.ElementLevelLiquidCode:
    """
    Builds the `{% render 'main_html', ... %}` call and wraps it in an
    ElementLevelLiquidCode, matching the `main_html.liquid` contract:

      {% render 'main_html',
         embed_html: section.settings.map_link,
         class: 'min-h-[320px] md:min-h-[560px]',
         aria_label: 'Office location',
         element_id: 'map-01',
         block_type: 'contact_section',
         block_index: 2
      %}
    """
    snippet_content = _load_main_html_snippet(asset_mapper=asset_mapper)

    block_type_liquid = "'" + block_type + "'" if block_type is not None else "'wwai_base_settings'"
    block_index_liquid = "forloop.index0" if block_type is not None else "-1"

    liquid_code = (
        "{%- render 'main_html',\n"
        "   embed_html: " + embed_html_var + ",\n"
        "   class: '" + class_attr + "',\n"
        "   aria_label: " + aria_label_var + ",\n"
        "   element_id: '" + element_id + "',\n"
        "   block_type: " + block_type_liquid + ",\n"
        "   block_index: " + block_index_liquid + "\n"
        "-%}"
    )

    return liquid_code_generation.ElementLevelLiquidCode(
        liquid_code=liquid_code,
        snippets={"main_html": snippet_content},
        js_assets={},
    )


def create_element(element_code_generation_config, class_names, asset_mapper=None):
    """
    HTML / embed builder.

    Uses element-level properties to generate a `{% render 'main_html', ... %}`
    call wired to section/block settings.
    """
    if not class_names:
        raise ValueError("Class names list cannot be empty.")

    # 1) Get Liquid variables from schema
    html_attr_vars = element_builder_utils.get_html_attribute_variables(
        element_code_generation_config
    )
    # Merchant-provided embed HTML (e.g., map iframe, YouTube iframe)
    embed_html_var = html_attr_vars[element_builder_constants.HTML_LINK_VAR_LABEL]

    # ADA / accessibility
    aria_label_var = html_attr_vars[element_builder_constants.HTML_ARIA_LABEL_VAR_LABEL]

    # 2) Join CSS classes
    class_attr = " ".join(class_names)

    # 3) Build and return Liquid code object
    return _generate_html_liquid(
        embed_html_var=embed_html_var,
        aria_label_var=aria_label_var,
        class_attr=class_attr,
        element_id=element_code_generation_config.element_id,
        block_type=element_code_generation_config.block_type,
        asset_mapper=asset_mapper,
    )
