from pathlib import Path

from template_json_builder.code_generator.html_element_builder import element_builder_utils
from template_json_builder.code_generator.html_element_builder import element_builder_constants
from template_json_builder.models.schema_and_code.generation import liquid_code_generation


def _load_main_select_snippet(asset_mapper=None) -> str:
    """
    Loads the 'main_select' snippet either from the asset_mapper (DB)
    or from the local filesystem under core_element_snippet_renders.

    This is the HTML <select> renderer, analogous to the example:
      {% render 'core-select', ... %}
    but using the naming convention 'main_select'.
    """
    snippet_name = "main_select"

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


def _generate_dropdown_liquid(
    name_var: str,
    placeholder_var: str,
    is_required_var: str,
    aria_label_var: str,
    layout_span_var: str,
    options_var: str,
    color_var: str,
    class_attr: str,
    element_id: str,
    block_type: str | None,
    asset_mapper=None,
) -> liquid_code_generation.ElementLevelLiquidCode:
    """
    Builds the `{% render 'main_select', ... %}` call and wraps it in an
    ElementLevelLiquidCode, using:
      - name (HTML_ATTRIBUTE)
      - layout_span (HTML_ATTRIBUTE)
      - aria-label (HTML_ATTRIBUTE)
      - is_required (HTML_ATTRIBUTE)
      - placeholder (CONTENT)
      - options (CONTENT)
      - color (CSS_PROPERTY with property_field_name 'color')
    """
    snippet_content = _load_main_select_snippet(asset_mapper=asset_mapper)

    block_type_liquid = "'" + block_type + "'" if block_type is not None else "'wwai_base_settings'"
    block_index_liquid = "forloop.index0" if block_type is not None else "-1"

    liquid_code = (
        "{%- render 'main_select',\n"
        "   name: " + name_var + ",\n"
        "   class: '" + class_attr + "',\n"
        "   layout_span: " + layout_span_var + ",\n"
        "   required: " + is_required_var + ",\n"
        "   color: " + color_var + ",\n"
        "   placeholder_label: " + placeholder_var + ",\n"
        "   placeholder_selected: true,\n"
        "   options_string: " + options_var + ",\n"
        "   aria_label: " + aria_label_var + ",\n"
        "   element_id: '" + element_id + "',\n"
        "   block_type: " + block_type_liquid + ",\n"
        "   block_index: " + block_index_liquid + "\n"
        "-%}"
    )

    return liquid_code_generation.ElementLevelLiquidCode(
        liquid_code=liquid_code,
        snippets={"main_select": snippet_content},
        js_assets={},
    )


def create_element(element_code_generation_config, class_names, asset_mapper=None):
    """
    DROPDOWN (<select>) builder.

    Uses element-level properties -> HTML/content/styling variables and generates a
    `{% render 'main_select', ... %}` call wired to section/block settings.
    """
    if not class_names:
        raise ValueError("Class names list cannot be empty.")

    # 1) Mappings from schema properties to Liquid variables
    html_attr_vars = element_builder_utils.get_html_attribute_variables(
        element_code_generation_config
    )
    content_vars = element_builder_utils.get_content_property_variables(
        element_code_generation_config
    )
    # We need full device-specific map here because dropdown styling
    # includes both device-agnostic props (like color/background-color)
    # under key "" and device-specific props (font-size, padding) under
    # 'mobile' / 'desktop'. So we disable the device-agnostic validator.
    styling_vars = element_builder_utils.get_styling_property_variables(
        element_code_generation_config,
        check_device_agnostic=False,
    )

    name_var = html_attr_vars[element_builder_constants.DROPDOWN_NAME_VAR_LABEL]
    aria_label_var = html_attr_vars[element_builder_constants.DROPDOWN_ARIA_LABEL_VAR_LABEL]
    is_required_var = html_attr_vars[element_builder_constants.DROPDOWN_IS_REQUIRED_VAR_LABEL]

    placeholder_var = content_vars[element_builder_constants.DROPDOWN_PLACEHOLDER_VAR_LABEL]
    options_var = content_vars[element_builder_constants.DROPDOWN_OPTIONS_VAR_LABEL]
    layout_span_var = html_attr_vars[element_builder_constants.DROPDOWN_LAYOUT_SPAN_VAR_LABEL]

    # Styling property: color (property_field_name == "color")
    # Lives in the device-agnostic bucket with key "".
    color_var = styling_vars[""]["color"]

    # 2) Join CSS classes
    class_attr = " ".join(class_names)

    # 3) Build and return Liquid code object
    return _generate_dropdown_liquid(
        name_var=name_var,
        placeholder_var=placeholder_var,
        is_required_var=is_required_var,
        aria_label_var=aria_label_var,
        layout_span_var=layout_span_var,
        options_var=options_var,
        color_var=color_var,
        class_attr=class_attr,
        element_id=element_code_generation_config.element_id,
        block_type=element_code_generation_config.block_type,
        asset_mapper=asset_mapper,
    )
