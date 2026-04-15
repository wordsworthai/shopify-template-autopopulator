from template_json_builder.models.schema_and_code.generation import element_creation
from template_json_builder.code_generator.schema_generator import control_variable_schema_generator
from template_json_builder.models.schema_and_code import section_schema_properties
from typing import List, Dict
from template_json_builder.models.schema_and_code import ElementLevelLiquidCode


def build_html_code_from_control_schema(
    section_settings_schema: List[Dict],
    block_type_to_block_settings_schema: Dict[str, List[Dict]]
) -> ElementLevelLiquidCode:
    """
    Validates control schema and returns an ElementLevelLiquidCode instance.

    Args:
        section_settings_schema (List[Dict]): Section-level schema entries.
        block_type_to_block_settings_schema (Dict[str, List[Dict]]): Block-level schema entries.

    Returns:
        ElementLevelLiquidCode: The generated control wrapper element.

    Raises:
        ValueError: If schema is invalid or incomplete.
    """
    # Determine schema location
    if section_settings_schema:
        control_schema = section_settings_schema
        liquid_prefix = "section.settings"
        is_inside_block = False
        block_type = None
    elif block_type_to_block_settings_schema:
        if len(block_type_to_block_settings_schema) != 1:
            raise ValueError("Only one block type allowed for control-based rendering")
        block_type, block_schema = next(iter(block_type_to_block_settings_schema.items()))
        control_schema = block_schema
        liquid_prefix = "block.settings"
        is_inside_block = True
    else:
        raise ValueError("Control schema must exist in either section or block settings")

    if not isinstance(control_schema, list) or len(control_schema) != 2:
        raise ValueError("Control schema must be a list with exactly 2 elements: [header, checkbox/select]")

    header = control_schema[0]
    control = control_schema[1]

    if header.get("type") != "header":
        raise ValueError("First control schema element must be of type 'header'")

    control_type = control.get("type")
    if control_type not in ["checkbox", "select"]:
        raise ValueError("Second control schema element must be a 'checkbox' or 'select'")

    control_id = control.get("id")
    if not control_id:
        raise ValueError("Control input must have an 'id'")

    possible_options = []
    # Create conditional Liquid code
    if control_type == "checkbox":
        liquid_code = (
            "{% if " + liquid_prefix + "." + control_id + " %}\n"
            "  <!-- CHECKBOX_CONDITIONAL_ELEMENT_CODE -->\n"
            "{% endif %}"
        )
    else:  # select
        options = control.get("options", [])
        if not options:
            raise ValueError("Select must have options")
        lines = [f"{{% case {liquid_prefix}.{control_id} %}}"]
        for opt in options:
            val = opt.get("value")
            possible_options.append(val)
            if val:
                lines.append(f"  {{% when '{val}' %}}")
                lines.append(f"    <!-- SELECT_CONDITIONAL_ELEMENT_CODE_{val.upper()} -->")
        lines.append("{% endcase %}")
        liquid_code = "\n".join(lines)

    return ElementLevelLiquidCode(
        liquid_code=liquid_code,
        snippets={},
        js_assets={},
        css_assets={},
        is_element_inside_block=is_inside_block,
        block_type=block_type,
        element_type="control_checkbox" if control_type == "checkbox" else "control_select",
        metadata={'options': possible_options}
    )


def build_control_variable(
    element_data: section_schema_properties.ControlVariablesData
) -> element_creation.ElementCreationResult:
    """
    Processes a control variable to generate schema.

    Args:
        element_data: The data object for the element being processed.

    Returns:
        ElementCreationResult: Encapsulates all the generated artifacts for the element.
    """
    # Generate element-level schema
    section_settings_schema, block_type_to_block_settings_schema = control_variable_schema_generator.generate_shopify_schema_entry_from_control_data(
        element_data
    )

    html_code = build_html_code_from_control_schema(section_settings_schema, block_type_to_block_settings_schema)

    # Return all results encapsulated in a dataclass
    return element_creation.ElementCreationResult(
        section_settings_schema=section_settings_schema,
        block_type_to_block_settings_schema=block_type_to_block_settings_schema,
        css_class_names=[],
        css_strings_output="",
        custom_css_string="",
        custom_css_class_list=[],
        html_code=html_code,
        js_code=None
    )
