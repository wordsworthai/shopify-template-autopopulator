from template_json_builder.models.schema_and_code import element_level_properties
from typing import List, Dict

def print_categorized_rules(categorized_rules: element_level_properties.CategorizedCSSRules):
    print("Base properties:")
    for rule in categorized_rules.base_properties:
        print(rule)
    print("Desktop properties:")
    for rule in categorized_rules.desktop_properties:
        print(rule)
    print("Rich text font base:")
    for rule in categorized_rules.rich_text_font_base:
        print(rule)
    print("Rich text font desktop:")
    for rule in categorized_rules.rich_text_font_desktop:
        print(rule)
    print("Base hover properties:")
    for rule in categorized_rules.base_hover_properties:
        print(rule)
    print("Rich text font hover properties:")
    for rule in categorized_rules.rich_text_font_hover_properties:
        print(rule)


from typing import List, Dict, Tuple

def _indent_lines(s: str, spaces: int = 2) -> str:
    pad = " " * spaces
    return "\n".join(pad + line if line.strip() else line for line in s.splitlines())

def _extract_rules(rule_dicts: List[Dict[str, str]]) -> List[str]:
    return [d.get("rule", "").strip() for d in rule_dicts if d.get("rule", "").strip()]

def _split_placeholder_rules(base_rules: List[str]) -> Tuple[List[str], List[str]]:
    base_out: List[str] = []
    placeholder_out: List[str] = []

    for r in base_rules:
        if "placeholder_color" in r:
            placeholder_out.append(
                r.replace("placeholder_color:", "color:")
                 .replace("placeholder_color :", "color:")
            )
        else:
            base_out.append(r)

    return base_out, placeholder_out

def _split_focus_rules(hover_rules: List[str]) -> List[str]:
    out: List[str] = []
    for r in hover_rules:
        if "border-color:focus:" in r:
            out.append(r.replace("border-color:focus:", "border-color:"))
        else:
            out.append(r)
    return out

def _ensure_border_style(base_rules: List[str]) -> List[str]:
    joined = "\n".join(base_rules)
    has_border_width = "border-width" in joined or "border:" in joined
    has_border_color = "border-color" in joined or "border:" in joined
    has_border_style = "border-style" in joined or "border:" in joined

    if (has_border_width or has_border_color) and not has_border_style:
        return base_rules + ["border-style: solid;"]
    return base_rules

def _build_selector(class_prefix: str, element_class_name: str) -> str:
    """
    If class_prefix is provided, treat it as a wrapper selector and create a descendant selector.
    Examples:
      class_prefix=".section-{{ section.id }}" -> ".section-{{ section.id }} .input_section_class"
      class_prefix=".section-{{ section.id }} .input-wrapper" -> ".section-{{ section.id }} .input-wrapper .input_section_class"
      class_prefix="" -> ".input_section_class"
    """
    prefix = (class_prefix or "").strip()
    if not prefix:
        return "." + element_class_name

    # Ensure we don't end up with ".foo..bar"
    # Also ensure we have a space between prefix and the class selector.
    return prefix + " ." + element_class_name

def build_input_css_class_string(
    element_class_name: str,
    element_type: str,
    categorized_rules,  # CategorizedCSSRules
    class_prefix: str = "",
    use_focus_visible: bool = False
) -> str:
    """
    Generates CSS for inputs/textareas from CategorizedCSSRules.
    Produces:
      base selector
      ::placeholder selector
      :focus or :focus-visible selector
      desktop @media overrides
    """

    # 1) Collect rules
    base_rules = _extract_rules(categorized_rules.base_properties)
    desktop_rules = _extract_rules(categorized_rules.desktop_properties)
    hover_rules = _extract_rules(categorized_rules.base_hover_properties)

    # 2) Placeholder split + rewrite
    base_rules, placeholder_rules = _split_placeholder_rules(base_rules)

    # 3) Focus split + rewrite
    focus_rules = _split_focus_rules(hover_rules)

    # 4) Ensure border-style
    base_rules = _ensure_border_style(base_rules)

    # 5) Selectors (DESCENDANT FIX)
    base_selector = _build_selector(class_prefix, element_class_name)
    placeholder_selector = base_selector + "::placeholder"
    focus_selector = base_selector + (":focus-visible" if use_focus_visible else ":focus")

    desktop_media_open = "@media (min-width: 769px) {"
    desktop_media_close = "}"

    chunks: List[str] = []

    # Base
    if base_rules:
        chunks.append(
            base_selector + " {\n" +
            _indent_lines("\n".join(base_rules), 2) +
            "\n}"
        )

    # Placeholder
    if placeholder_rules:
        chunks.append(
            placeholder_selector + " {\n" +
            _indent_lines("\n".join(placeholder_rules), 2) +
            "\n}"
        )

    # Focus
    if focus_rules:
        chunks.append(
            focus_selector + " {\n" +
            _indent_lines("\n".join(focus_rules), 2) +
            "\n}"
        )

    # Desktop overrides
    if desktop_rules:
        desktop_inner = (
            base_selector + " {\n" +
            _indent_lines("\n".join(desktop_rules), 2) +
            "\n}"
        )

        chunks.append(
            desktop_media_open + "\n" +
            _indent_lines(desktop_inner, 2) + "\n" +
            desktop_media_close
        )

    return "\n\n".join(chunks) + ("\n" if chunks else "")
    

from typing import List, Dict, Set


def _filter_rules_by_subtypes(rule_dicts: List[Dict[str, str]], allowed_subtypes: Set[str]) -> List[str]:
    out: List[str] = []
    for d in rule_dicts:
        rule = (d.get("rule") or "").strip()
        subtype = (d.get("property_field_subtype") or "").strip()
        if rule and subtype in allowed_subtypes:
            out.append(rule)
    return out


def _ensure_border_style_and_width(rules: List[str]) -> List[str]:
    """
    If border-color exists but border-style / border-width aren't specified anywhere,
    inject:
      border-style: solid;
      border-width: 1px;
    """
    joined = "\n".join(rules)

    has_border_color = "border-color" in joined or "border:" in joined
    has_border_style = "border-style" in joined or "border:" in joined
    has_border_width = "border-width" in joined or "border:" in joined

    out = list(rules)
    if has_border_color and not has_border_style:
        out.append("border-style: solid;")
    if has_border_color and not has_border_width:
        out.append("border-width: 1px;")
    return out


def _rewrite_checked_rules(state_rules: List[str]) -> List[str]:
    """
    Rewrites:
      background-color:checked: X;  -> background-color: X;
      background:checked: X;        -> background: X;
    Keeps any Liquid if-blocks intact.
    """
    out: List[str] = []
    for r in state_rules:
        rr = r
        rr = rr.replace("background-color:checked:", "background-color:")
        rr = rr.replace("background-color:checked :", "background-color:")
        rr = rr.replace("background:checked:", "background:")
        rr = rr.replace("background:checked :", "background:")
        out.append(rr)
    return out


def build_checkbox_css_class_string(
    element_class_name: str,
    element_type: str,
    categorized_rules,  # CategorizedCSSRules
    class_prefix: str = "",
    control_class_name: str = "checkbox__control",
    label_class_name: str = "checkbox__label",
    use_focus_visible: bool = True,
    emit_focus_outline: bool = True,
    focus_outline_width_px: int = 2,
    focus_outline_offset_px: int = 2,
    enable_custom_checkbox_appearance: bool = True,
) -> str:
    """
    Styles the checkbox CONTROL + LABEL (not the container).

    Uses your new subtypes to split:
    - Label rules: TEXT_STYLES_LABEL, COLOR_LABEL
    - Control rules: BORDER_STYLES_CONTROL, COLOR_CONTROL, DIMENSION_STYLES
    - Checked rules: from base_hover_properties (COLOR_CONTROL_CHECKED) rewritten from background-color:checked:
    - Desktop label: from desktop_properties (TEXT_STYLES_LABEL)
    """

    # ── 1) Split base into control vs label rules by subtype ──
    label_base_rules = _filter_rules_by_subtypes(
        categorized_rules.base_properties,
        {"TEXT_STYLES_LABEL", "COLOR_LABEL"},
    )

    control_base_rules = _filter_rules_by_subtypes(
        categorized_rules.base_properties,
        {"BORDER_STYLES_CONTROL", "COLOR_CONTROL", "DIMENSION_STYLES"},
    )

    # Desktop label overrides (e.g., font-size desktop)
    label_desktop_rules = _filter_rules_by_subtypes(
        categorized_rules.desktop_properties,
        {"TEXT_STYLES_LABEL"},
    )

    # Checked state (control)
    state_rules = _extract_rules(categorized_rules.base_hover_properties)
    checked_rules = _rewrite_checked_rules(state_rules)

    # ── 2) Make borders render on CONTROL if border-color exists ──
    control_base_rules = _ensure_border_style_and_width(control_base_rules)

    # ── 3) Selectors ──
    wrapper_selector = _build_selector(class_prefix, element_class_name)
    control_selector = wrapper_selector + " ." + control_class_name
    label_selector = wrapper_selector + " ." + label_class_name
    checked_selector = control_selector + ":checked"
    focus_selector = control_selector + (":focus-visible" if use_focus_visible else ":focus")

    desktop_media_open = "@media (min-width: 769px) {"
    desktop_media_close = "}"

    chunks: List[str] = []

    # ── 4) CONTROL base block ──
    final_control_rules = list(control_base_rules)
    if enable_custom_checkbox_appearance:
        # ensures background-color/border-radius/width/height actually apply consistently
        final_control_rules = [
            "appearance: none;",
            "-webkit-appearance: none;",
            "display: inline-block;",
            "box-sizing: border-box;",
            "vertical-align: middle;",
            "cursor: pointer;",
        ] + final_control_rules

    if final_control_rules:
        chunks.append(
            control_selector + " {\n" +
            _indent_lines("\n".join(final_control_rules), 2) +
            "\n}"
        )

    # ── 5) LABEL base block ──
    if label_base_rules:
        chunks.append(
            label_selector + " {\n" +
            _indent_lines("\n".join(label_base_rules), 2) +
            "\n}"
        )

    # ── 6) CHECKED state (CONTROL) ──
    if checked_rules:
        chunks.append(
            checked_selector + " {\n" +
            _indent_lines("\n".join(checked_rules), 2) +
            "\n}"
        )

    # ── 7) Desktop label overrides ──
    if label_desktop_rules:
        desktop_inner = (
            label_selector + " {\n" +
            _indent_lines("\n".join(label_desktop_rules), 2) +
            "\n}"
        )
        chunks.append(
            desktop_media_open + "\n" +
            _indent_lines(desktop_inner, 2) + "\n" +
            desktop_media_close
        )

    # ── 8) Focus outline hook (CONTROL) ──
    if emit_focus_outline:
        focus_rules = [
            "outline: " + str(focus_outline_width_px) + "px solid currentColor;",
            "outline-offset: " + str(focus_outline_offset_px) + "px;",
        ]
        chunks.append(
            focus_selector + " {\n" +
            _indent_lines("\n".join(focus_rules), 2) +
            "\n}"
        )

    return "\n\n".join(chunks) + ("\n" if chunks else "")


def build_dropdown_css_class_string(
    element_class_name: str,
    element_type: str,
    categorized_rules,  # CategorizedCSSRules
    class_prefix: str = "",
    use_focus_visible: bool = True,
    emit_focus_outline: bool = True,
    focus_outline_width_px: int = 2,
    focus_outline_offset_px: int = 2,
    add_box_sizing: bool = True,
    reset_native_appearance: bool = True,
) -> str:
    """
    Generates CSS for a dropdown (<select>) from CategorizedCSSRules.

    Output:
    1) Base -> <prefix> .<element_class_name>
    2) Desktop overrides -> @media (min-width: 769px)
    3) Optional focus-visible outline
    """

    base_rules = _extract_rules(categorized_rules.base_properties)
    desktop_rules = _extract_rules(categorized_rules.desktop_properties)

    # Ensure borders render reliably
    base_rules = _ensure_border_style_and_width(base_rules)

    # ───────── Normalization rules (form-control defaults) ─────────
    normalization_rules = []

    if add_box_sizing and not any("box-sizing" in r for r in base_rules):
        normalization_rules.append("box-sizing: border-box;")

    if reset_native_appearance and not any("appearance:" in r for r in base_rules):
        normalization_rules.extend([
            "appearance: none;",
            "-webkit-appearance: none;",
        ])

    # UX / alignment defaults
    if not any("cursor:" in r for r in base_rules):
        normalization_rules.append("cursor: pointer;")

    if not any("vertical-align:" in r for r in base_rules):
        normalization_rules.append("vertical-align: middle;")

    if normalization_rules:
        base_rules = normalization_rules + base_rules

    # ───────── Build selector ─────────
    prefix = (class_prefix or "").strip()
    class_sel = "." + element_class_name
    base_selector = f"{prefix} {class_sel}" if prefix else class_sel

    focus_selector = base_selector + (":focus-visible" if use_focus_visible else ":focus")

    desktop_media_open = "@media (min-width: 769px) {"
    desktop_media_close = "}"

    chunks: List[str] = []

    # Base styles
    if base_rules:
        chunks.append(
            base_selector + " {\n" +
            _indent_lines("\n".join(base_rules), 2) +
            "\n}"
        )

    # Desktop overrides
    if desktop_rules:
        desktop_inner = (
            base_selector + " {\n" +
            _indent_lines("\n".join(desktop_rules), 2) +
            "\n}"
        )
        chunks.append(
            desktop_media_open + "\n" +
            _indent_lines(desktop_inner, 2) + "\n" +
            desktop_media_close
        )

    # Focus outline (accessibility)
    if emit_focus_outline:
        focus_rules = [
            f"outline: {focus_outline_width_px}px solid currentColor;",
            f"outline-offset: {focus_outline_offset_px}px;",
        ]
        chunks.append(
            focus_selector + " {\n" +
            _indent_lines("\n".join(focus_rules), 2) +
            "\n}"
        )

        if use_focus_visible:
            chunks.append(
                base_selector + ":focus:not(:focus-visible) {\n" +
                _indent_lines("outline: none;", 2) +
                "\n}"
            )

    return "\n\n".join(chunks) + ("\n" if chunks else "")


def build_css_class_string(
    element_class_name: str,
    element_type: str,
    categorized_rules: element_level_properties.CategorizedCSSRules,
    class_prefix: str = ""
) -> str:
    if element_type == "input":
        return build_input_css_class_string(element_class_name, element_type, categorized_rules, class_prefix)
    elif element_type == "checkbox":
        return build_checkbox_css_class_string(element_class_name, element_type, categorized_rules, class_prefix)
    elif element_type == "dropdown":
        return build_dropdown_css_class_string(element_class_name, element_type, categorized_rules, class_prefix)
    else:
        assert False, f"Invalid element type: {element_type}"