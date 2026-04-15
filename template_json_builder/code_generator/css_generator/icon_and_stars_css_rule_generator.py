from template_json_builder.models.schema_and_code import element_level_properties

def generate_icon_css_mobile(rules, prefixed_class_name):
    svg_img_rules = []
    svg_only_rules = []
    svg_path_rules = []

    for rule_obj in rules:
        rule = rule_obj['rule']
        subtype = rule_obj.get('property_field_subtype')

        if subtype == 'SVG_IMG':
            svg_img_rules.append(rule)
        elif subtype == 'SVG':
            svg_only_rules.append(rule)
        elif subtype == 'SVG_PATH':
            svg_path_rules.append(rule)

    def indent_rule(rule):
        lines = rule.strip().split('\n')
        indented = []
        for line in lines:
            stripped = line.strip()
            if stripped.startswith('{%'):
                indented.append(f"  {stripped}")
            else:
                indented.append(f"    {stripped}")
        return '\n'.join(indented)

    # SVG + IMG combined rules
    combined_selector = ""
    if svg_img_rules:
        combined_selector = f"{prefixed_class_name} svg,\n{prefixed_class_name} img {{\n"
        for rule in svg_img_rules:
            combined_selector += indent_rule(rule) + '\n'
        combined_selector += "}\n\n"

    # SVG-only rules
    svg_only_selector = ""
    if svg_only_rules:
        svg_only_selector = f"{prefixed_class_name} svg {{\n"
        for rule in svg_only_rules:
            svg_only_selector += indent_rule(rule) + '\n'
        svg_only_selector += "}\n\n"

    # SVG path rules
    svg_path_selector = ""
    if svg_path_rules:
        svg_path_selector = f"{prefixed_class_name} svg path {{\n"
        for rule in svg_path_rules:
            svg_path_selector += indent_rule(rule) + '\n'
        svg_path_selector += "}\n"

    return combined_selector + svg_only_selector + svg_path_selector


def wrap_with_desktop_media_query(css_block):
    indented_css = []
    for line in css_block.strip().split('\n'):
        indented_css.append(f"  {line.rstrip()}")

    return "@media (min-width: 769px) {\n" + '\n'.join(indented_css) + "\n}"


def generate_icon_static_css(prefixed_class_name):
    return f"""{prefixed_class_name} svg,
{prefixed_class_name} img {{
  display: block;
}}

{prefixed_class_name} svg:hover {{
  transform: scale(1.05);
}}
"""

def generate_final_icon_css(icon_rules_css_mobile, icon_rules_css_desktop, icon_static_css):
    return f"{icon_static_css}\n{icon_rules_css_mobile}\n{icon_rules_css_desktop}"


def generate_static_star_css(prefixed_class_name):
    return f"""
{prefixed_class_name} img {{
  display: inline-flex;
}}

{prefixed_class_name} svg path {{
  {{% if section.settings.star_stroke != "transparent" %}}
    stroke-width: 2px;
  {{% endif %}}
}}
""".strip()


def generate_dynamic_star_css(rules, prefixed_class_name):
    svg_rules = []
    svg_path_rules = []

    for rule_obj in rules:
        rule = rule_obj['rule']
        subtype = rule_obj.get('property_field_subtype')

        if subtype == 'SVG':
            svg_rules.append(rule.strip())
        elif subtype == 'SVG_PATH':
            svg_path_rules.append(rule.strip())

    css_output = ""

    if svg_rules:
        css_output += f"{prefixed_class_name} svg {{\n"
        for rule in svg_rules:
            lines = rule.split('\n')
            for line in lines:
                css_output += f"  {line.strip()}\n"
        css_output += "}\n\n"

    if svg_path_rules:
        css_output += f"{prefixed_class_name} svg path {{\n"
        for rule in svg_path_rules:
            lines = rule.split('\n')
            for line in lines:
                css_output += f"  {line.strip()}\n"
        css_output += "}"

    return css_output


def build_css_class_string(
    element_class_name: str,
    element_type: str,
    categorized_rules: element_level_properties.CategorizedCSSRules,
    class_prefix: str = ""
) -> str:
    prefixed_class_name = class_prefix.strip() + " ." + element_class_name
    # assert len(categorized_rules.base_properties) > 0, (element_type, element_class_name)
    assert len(categorized_rules.rich_text_font_base) == 0
    assert len(categorized_rules.rich_text_font_desktop) == 0
    assert len(categorized_rules.base_hover_properties) == 0
    assert len(categorized_rules.rich_text_font_hover_properties) == 0

    if element_type == "icon":
        # assert len(categorized_rules.desktop_properties) > 0
        icon_rules_css_mobile = generate_icon_css_mobile(categorized_rules.base_properties, prefixed_class_name)
        icon_rules_css_desktop = wrap_with_desktop_media_query(generate_icon_css_mobile(categorized_rules.desktop_properties, prefixed_class_name))
        icon_static_css = generate_icon_static_css(prefixed_class_name)
        return generate_final_icon_css(icon_rules_css_mobile, icon_rules_css_desktop, icon_static_css)
    else:
        stars_static_css = generate_static_star_css(prefixed_class_name)
        stars_dynamic_css_mobile = generate_dynamic_star_css(categorized_rules.base_properties, prefixed_class_name)
        stars_dynamic_css_desktop = wrap_with_desktop_media_query(generate_dynamic_star_css(categorized_rules.desktop_properties, prefixed_class_name))
        return f"{stars_static_css}\n{stars_dynamic_css_mobile}\n{stars_dynamic_css_desktop}"