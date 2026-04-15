from pathlib import Path

from template_json_builder.code_generator.html_element_builder import element_builder_utils
from template_json_builder.code_generator.html_element_builder import element_builder_constants
from template_json_builder.models.schema_and_code.generation import liquid_code_generation


def _load_core_text_input_snippet(asset_mapper=None) -> str:
    """
    Loads the 'core-text-input' snippet either from the asset_mapper (DB) or
    from the local filesystem under core_element_snippet_renders.
    """
    snippet_name = "main_text_input"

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


def _generate_input_liquid(
    name_var: str,
    placeholder_var: str,
    aria_label_var: str,
    is_required_var: str,
    type_var: str,
    minlength_var: str,
    num_rows_var: str,
    layout_span_var: str,
    class_attr: str,
    element_id: str,
    block_type: str | None,
    asset_mapper=None,
) -> liquid_code_generation.ElementLevelLiquidCode:
    """
    Builds the `{% render 'core-text-input', ... %}` call and wraps it
    in an ElementLevelLiquidCode, similar to button/link/video builders.
    """
    snippet_content = _load_core_text_input_snippet(asset_mapper=asset_mapper)

    block_type_liquid = "'" + block_type + "'" if block_type is not None else "'wwai_base_settings'"
    block_index_liquid = "forloop.index0" if block_type is not None else "-1"

    # For now, use element_id as the id param. We can later evolve this
    # to append block/section ids similar to video/star if needed.
    id_liquid = "'" + element_id + "'"

    liquid_code = (
        "{%- render 'main_text_input',\n"
        "   type: " + type_var + ",\n"
        "   name: " + name_var + ",\n"
        "   class: '" + class_attr + "',\n"
        "   layout_span: " + layout_span_var + ",\n"
        "   rows: " + num_rows_var + ",\n"
        "   placeholder: " + placeholder_var + ",\n"
        "   required: " + is_required_var + ",\n"
        "   minlength: " + minlength_var + ",\n"
        "   aria_label: " + aria_label_var + ",\n"
        "   element_id: '" + element_id + "',\n"
        "   block_type: " + block_type_liquid + ",\n"
        "   block_index: " + block_index_liquid + "\n"
        "-%}"
    )

    return liquid_code_generation.ElementLevelLiquidCode(
        liquid_code=liquid_code,
        snippets={"main_text_input": snippet_content},
        js_assets={},
    )


def create_element(element_code_generation_config, class_names, asset_mapper=None):
    """
    INPUT builder.

    Uses element-level properties -> HTML attribute variables and generates a
    `{% render 'main_text_input', ... %}` call wired to section/block settings.
    """
    if not class_names:
        raise ValueError("Class names list cannot be empty.")

    # 1) Compute mapping from schema properties -> liquid vars
    html_attr_vars = element_builder_utils.get_html_attribute_variables(
        element_code_generation_config
    )

    name_var = html_attr_vars[element_builder_constants.INPUT_NAME_VAR_LABEL]
    placeholder_var = html_attr_vars[element_builder_constants.INPUT_PLACEHOLDER_VAR_LABEL]
    aria_label_var = html_attr_vars[element_builder_constants.INPUT_ARIA_LABEL_VAR_LABEL]
    is_required_var = html_attr_vars[element_builder_constants.INPUT_IS_REQUIRED_VAR_LABEL]
    type_var = html_attr_vars[element_builder_constants.INPUT_TYPE_VAR_LABEL]
    minlength_var = html_attr_vars[element_builder_constants.INPUT_MINLENGTH_VAR_LABEL]
    num_rows_var = html_attr_vars[element_builder_constants.INPUT_NUM_ROWS_VAR_LABEL]
    layout_span_var = html_attr_vars[element_builder_constants.INPUT_LAYOUT_SPAN_VAR_LABEL]

    # 2) Join CSS classes
    class_attr = " ".join(class_names)

    # 3) Build and return Liquid code object
    return _generate_input_liquid(
        name_var=name_var,
        placeholder_var=placeholder_var,
        aria_label_var=aria_label_var,
        is_required_var=is_required_var,
        type_var=type_var,
        minlength_var=minlength_var,
        num_rows_var=num_rows_var,
        layout_span_var=layout_span_var,
        class_attr=class_attr,
        element_id=element_code_generation_config.element_id,
        block_type=element_code_generation_config.block_type,
        asset_mapper=asset_mapper,
    )