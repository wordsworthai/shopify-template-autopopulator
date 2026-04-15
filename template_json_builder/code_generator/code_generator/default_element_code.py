from template_json_builder.models.schema_and_code import ElementLevelLiquidCode

def get_default_element_liquid_code() -> ElementLevelLiquidCode:
    return ElementLevelLiquidCode(
        liquid_code="{% comment %} Default Liquid {% endcomment %}",
        snippets={},  # Required, cannot be None
        js_assets={},  # Optional, defaults to {}
        css_assets={},  # Optional, defaults to {}
        is_element_inside_block=False,
        block_type=None,
        element_type=None,
        metadata={}  # Optional, defaults to {}
)
