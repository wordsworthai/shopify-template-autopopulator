from pathlib import Path

from template_json_builder.code_generator.html_element_builder import element_builder_utils
from template_json_builder.code_generator.html_element_builder import element_builder_constants
from template_json_builder.models.schema_and_code import ElementLevelLiquidCode


def _generate_form_html(
    form_class: str,
    element_id: str,
    block_type: str | None,
    form_type_var: str,
    asset_mapper=None,
) -> ElementLevelLiquidCode:
    """
    Generates the HTML string for a form wrapper and <form> element, e.g.:

      <contact-card-form>
        <form
          id="ContactForm"
          novalidate
          data-wwai-form-type="{{ section.settings.form_type }}"
        >
        </form>
      </contact-card-form>
    """
    if block_type is not None:
        block_type_attr = 'data-wwai-block-type="' + block_type + '"'
        block_index_attr = 'data-wwai-block-index={{ forloop.index0 }}'
    else:
        block_type_attr = 'data-wwai-block-type="wwai_base_settings"'
        block_index_attr = 'data-wwai-block-index="-1"'

    # form_type_var is a Liquid variable like "section.settings.form_type"
    form_type_attr = 'data-wwai-form-type="{{ ' + form_type_var + ' }}"'

    # Build a stable, unique form id using element_id + block/section context
    # section-level: "'<element_id>' | append: '-' | append: section.id"
    # block-level:   "'<element_id>' | append: '-' | append: block.id"
    if block_type is not None:
        id_expr = "'" + element_id + "' | append: '-' | append: block.id"
    else:
        id_expr = "'" + element_id + "' | append: '-' | append: section.id"

    # Build nicely formatted Liquid with real newlines
    liquid_code = (
        "{% assign form_id = " + id_expr + " %}\n"
        "<contact-card-form class=\"" + form_class + "\"\n"
        "  data-wwai-element-id=\"" + element_id + "\"\n"
        "  " + block_type_attr + "\n"
        "  " + block_index_attr + ">\n"
        "  <form\n"
        "    id=\"{{ form_id }}\"\n"
        "    novalidate\n"
        "    " + form_type_attr + ">\n"
        "  </form>\n"
        "</contact-card-form>"
    )

    # Attach the contact-card-form JS so themes can include it as an asset
    # similarly to how video_builder attaches wwai-video-player.js.
    base_js_name = "contact-card-form.js"

    # Try to get JS from asset mapper first, then fallback to file system
    js_content = None
    if asset_mapper:
        js_content = asset_mapper.get_asset_content(base_js_name)

    if js_content is None:
        base_dir = Path(__file__).resolve().parent
        js_path = base_dir / "core_elements_js" / base_js_name
        if not js_path.exists():
            raise FileNotFoundError(f"JS file not found: {js_path}")
        with open(js_path, "r") as f:
            js_content = f.read()

    js_assets = {base_js_name: js_content}

    return ElementLevelLiquidCode(
        liquid_code=liquid_code,
        snippets={},
        js_assets=js_assets,
    )


def create_element(element_code_generation_config, class_names, asset_mapper=None):
    """
    FORM builder.

    Emits a <contact-card-form> wrapper with an inner <form> tag and
    a data-wwai-form-type attribute driven by the form_type HTML attribute
    from the element schema.
    """
    if not class_names:
        raise ValueError("Class names list cannot be empty.")

    # Map HTML attributes -> Liquid variables
    html_attr_vars = element_builder_utils.get_html_attribute_variables(
        element_code_generation_config
    )

    form_type_var = html_attr_vars[element_builder_constants.FORM_TYPE_VAR_LABEL]

    form_class = " ".join(class_names)

    return _generate_form_html(
        form_class=form_class,
        element_id=element_code_generation_config.element_id,
        block_type=element_code_generation_config.block_type,
        form_type_var=form_type_var,
        asset_mapper=asset_mapper,
    )
