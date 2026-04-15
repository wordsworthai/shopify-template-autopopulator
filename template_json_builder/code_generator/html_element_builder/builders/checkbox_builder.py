from pathlib import Path

from template_json_builder.code_generator.html_element_builder import element_builder_utils
from template_json_builder.code_generator.html_element_builder import element_builder_constants
from template_json_builder.models.schema_and_code.generation import liquid_code_generation


def _load_main_checkbox_snippet(asset_mapper=None) -> str:
    """
    Loads the 'main_checkbox' snippet either from the asset_mapper (DB)
    or from the local filesystem under core_element_snippet_renders.
    """
    snippet_name = "main_checkbox"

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


def _generate_checkbox_liquid(
    name_var: str,
    label_text_var: str,
    layout_span_var: str,
    is_required_var: str,
    aria_label_var: str,
    class_attr: str,
    element_id: str,
    block_type: str | None,
    asset_mapper=None,
) -> liquid_code_generation.ElementLevelLiquidCode:
    """
    Builds the `{% render 'main_checkbox', ... %}` call and wraps it
    in an ElementLevelLiquidCode, using your checkbox attributes:
      - name (HTML_ATTRIBUTE)
      - layout_span (HTML_ATTRIBUTE)
      - is_required (HTML_ATTRIBUTE)
      - aria-label (HTML_ATTRIBUTE)
      - label_text (CONTENT)
    """
    snippet_content = _load_main_checkbox_snippet(asset_mapper=asset_mapper)

    block_type_liquid = "'" + block_type + "'" if block_type is not None else "'wwai_base_settings'"
    block_index_liquid = "forloop.index0" if block_type is not None else "-1"

    liquid_code = (
        "{%- render 'main_checkbox',\n"
        "   name: " + name_var + ",\n"
        "   class: '" + class_attr + "',\n"
        "   layout_span: " + layout_span_var + ",\n"
        "   label_text: " + label_text_var + ",\n"
        "   required: " + is_required_var + ",\n"
        "   aria_label: " + aria_label_var + ",\n"
        "   element_id: '" + element_id + "',\n"
        "   block_type: " + block_type_liquid + ",\n"
        "   block_index: " + block_index_liquid + "\n"
        "-%}"
    )

    return liquid_code_generation.ElementLevelLiquidCode(
        liquid_code=liquid_code,
        snippets={"main_checkbox": snippet_content},
        js_assets={},
    )


def create_element(element_code_generation_config, class_names, asset_mapper=None):
    """
    CHECKBOX builder.

    Uses element-level properties -> HTML/content attribute variables and generates a
    `{% render 'main_checkbox', ... %}` call wired to section/block settings.
    """
    if not class_names:
        raise ValueError("Class names list cannot be empty.")

    # 1) Compute mapping from schema properties -> liquid vars
    html_attr_vars = element_builder_utils.get_html_attribute_variables(
        element_code_generation_config
    )
    content_vars = element_builder_utils.get_content_property_variables(
        element_code_generation_config
    )

    name_var = html_attr_vars[element_builder_constants.CHECKBOX_NAME_VAR_LABEL]
    is_required_var = html_attr_vars[element_builder_constants.CHECKBOX_IS_REQUIRED_VAR_LABEL]
    aria_label_var = html_attr_vars[element_builder_constants.CHECKBOX_ARIA_LABEL_VAR_LABEL]
    label_text_var = content_vars[element_builder_constants.CHECKBOX_LABEL_TEXT_VAR_LABEL]
    layout_span_var = html_attr_vars[element_builder_constants.CHECKBOX_LAYOUT_SPAN_VAR_LABEL]

    # Join CSS classes into a single class attribute
    class_attr = " ".join(class_names)

    # 2) Build and return Liquid code object
    return _generate_checkbox_liquid(
        name_var=name_var,
        label_text_var=label_text_var,
        is_required_var=is_required_var,
        aria_label_var=aria_label_var,
        layout_span_var=layout_span_var,
        class_attr=class_attr,
        element_id=element_code_generation_config.element_id,
        block_type=element_code_generation_config.block_type,
        asset_mapper=asset_mapper,
    )