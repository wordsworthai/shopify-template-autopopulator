from template_json_builder.models.schema_and_code import element_level_properties
from typing import List, Tuple
from template_json_builder.code_generator.css_generator import element_css_rule_generator_utils
from template_json_builder.code_generator.css_generator import element_property_css_rule_generator
from pprint import pprint
from template_json_builder.code_generator.schema_generator import element_property_schema_generation
from template_json_builder.code_generator.css_generator import icon_and_stars_css_rule_generator
from template_json_builder.code_generator.css_generator import additional_css_rule_generator
from template_json_builder.code_generator.css_generator import static_css_generator
from template_json_builder.code_generator.css_generator import input_dropdown_checkbox_css_rule_generator

def does_element_have_rich_text_content(element_info) -> bool:
    """
    Checks if the given element has a property with rich text content.

    Args:
        element_info: An object containing properties of an element.

    Returns:
        bool: True if the element has a rich text content property, False otherwise.
    """
    return any(
        property_info.styles_info.property_field_type == element_level_properties.PropertyFieldType.CONTENT.value
        and property_info.shopify_schema_info.shopify_schema_field_type == element_level_properties.ShopifySchemaFieldType.RICHTEXT.value
        for property_info in element_info.properties
    )


def categorize_css_rules(
    element_id: str,
    element_type: str,
    element_properties: list,
    section_settings_prefix: str,
    has_rich_text_content: bool
) -> element_level_properties.CategorizedCSSRules:
    """
    Categorizes CSS rules into different groups: base, hover, desktop, rich text font base, and rich text font desktop.

    Returns:
        CategorizedCSSRules: A Pydantic model containing categorized CSS rule lists.
    """
    categorized_rules = element_level_properties.CategorizedCSSRules()

    for element_property_info in element_properties:
        if element_property_info.styles_info.property_field_type not in [
            element_level_properties.PropertyFieldType.CSS_PROPERTY_HOVER.value,
            element_level_properties.PropertyFieldType.CSS_PROPERTY.value
        ]:
            continue

        is_hover = element_property_info.styles_info.property_field_type == element_level_properties.PropertyFieldType.CSS_PROPERTY_HOVER.value
        css_rules = element_property_css_rule_generator.generate_element_property_css_rule(
            section_settings_prefix=section_settings_prefix,
            element_id=element_id,
            element_property_info=element_property_info,
        )
        assert css_rules is not None

        if is_hover:
            assert len(css_rules) == 1 and "" in css_rules, (
                f"Hover properties must only generate a single rule with an empty key. "
                f"Found: {css_rules}"
            )

        for device, rule in css_rules.items():
            if is_hover:                
                if has_rich_text_content and element_property_info.styles_info.property_field_subtype in [element_level_properties.PropertyFieldSubType.TEXT_STYLES.value, element_level_properties.PropertyFieldSubType.TEXT_STYLES_HOVER.value]:
                    categorized_rules.rich_text_font_hover_properties.append({
                        "rule": rule,
                        "element_type": element_type,
                        "property_field_subtype": element_property_info.styles_info.property_field_subtype
                    })
                else:
                    categorized_rules.base_hover_properties.append({
                        "rule": rule,
                        "element_type": element_type,
                        "property_field_subtype": element_property_info.styles_info.property_field_subtype
                    })

            elif has_rich_text_content and element_property_info.styles_info.property_field_subtype == element_level_properties.PropertyFieldSubType.TEXT_STYLES.value:
                if device == "desktop":
                    categorized_rules.rich_text_font_desktop.append({
                        "rule": rule,
                        "element_type": element_type,
                        "property_field_subtype": element_property_info.styles_info.property_field_subtype
                    })
                else:
                    categorized_rules.rich_text_font_base.append({
                        "rule": rule,
                        "element_type": element_type,
                        "property_field_subtype": element_property_info.styles_info.property_field_subtype
                    })
            elif device == "desktop":
                categorized_rules.desktop_properties.append({
                        "rule": rule,
                        "element_type": element_type,
                        "property_field_subtype": element_property_info.styles_info.property_field_subtype
                })
            else:
                categorized_rules.base_properties.append({
                        "rule": rule,
                        "element_type": element_type,
                        "property_field_subtype": element_property_info.styles_info.property_field_subtype
                })

    return categorized_rules

    
def build_css_class_string(
    element_class_name: str,
    element_type: str,
    categorized_rules: element_level_properties.CategorizedCSSRules,
    class_prefix: str = "",
    element_code_generation_config: any = None
) -> str:
    """
    Builds the final CSS class string for the element.

    Args:
        element_class_name (str): The name of the CSS class.
        categorized_rules (CategorizedCSSRules): Categorized CSS rules.
        class_prefix (str): An optional prefix for the CSS class (e.g., ".section-{{ section.id }}").

    Returns:
        str: The complete CSS class string.
    """
    # pprint(categorized_rules.model_dump())

    if element_type == "icon" or element_type == "star":
        return icon_and_stars_css_rule_generator.build_css_class_string(
            element_class_name, 
            element_type, 
            categorized_rules, 
            class_prefix
        )
    elif element_type == "input" or element_type == "checkbox" or element_type == "dropdown":
        return input_dropdown_checkbox_css_rule_generator.build_css_class_string(
            element_class_name, 
            element_type, 
            categorized_rules, 
            class_prefix
        )

    css_class = ""
    # Add the section prefix to the class name
    assert not element_class_name.startswith(".")
    prefixed_class_name = "." + element_class_name
    if class_prefix.strip() != "":
        prefixed_class_name = class_prefix.strip() + " ." + element_class_name

    additional_css = additional_css_rule_generator.generate_addtional_css(
        element_type,
        element_code_generation_config, 
        prefixed_class_name
    )
    static_css = static_css_generator.generate_static_css(
        element_type,
        prefixed_class_name
    )

    # Regular properties
    if categorized_rules.base_properties:
        css_class += f"{prefixed_class_name} {{\n"
        css_class += element_property_css_rule_generator.indent_text(
            element_css_rule_generator_utils.concat_css_properties(categorized_rules.base_properties), num_spaces=2
        )
        css_class += "}\n"

    # Font-related properties for rich text (base/mobile)
    # Apply these font related properties both on element and its children.
    if categorized_rules.rich_text_font_base:
        if element_type in ["button", "link", "text"]:
            css_class += f"{prefixed_class_name},\n{prefixed_class_name} > * {{\n"
        else:
            css_class += f"{prefixed_class_name} > * {{\n"

        css_class += element_property_css_rule_generator.indent_text(
            element_css_rule_generator_utils.concat_css_properties(categorized_rules.rich_text_font_base), num_spaces=2
        )
        css_class += "}\n"

    # Hover rules
    if categorized_rules.base_hover_properties:
        css_class += f"{prefixed_class_name}:hover {{\n"
        css_class += element_property_css_rule_generator.indent_text(
            element_css_rule_generator_utils.concat_css_properties(categorized_rules.base_hover_properties), num_spaces=2
        )
        css_class += "}\n"

    # Font-related properties for rich text (base/mobile)
    # Apply these font related properties both on element and its children.
    if categorized_rules.rich_text_font_hover_properties:
        if element_type in ["button", "link", "text"]:
            css_class += f"{prefixed_class_name}:hover,\n{prefixed_class_name}:hover > *  {{\n"
        else:
            css_class += f"{prefixed_class_name}:hover > * {{\n"
        
        css_class += element_property_css_rule_generator.indent_text(
            element_css_rule_generator_utils.concat_css_properties(categorized_rules.rich_text_font_hover_properties), num_spaces=2
        )
        css_class += "}\n"

    # Desktop-specific rules inside a media query
    if categorized_rules.desktop_properties or categorized_rules.rich_text_font_desktop:
        css_class += "@media (min-width: 769px) {\n"
        if categorized_rules.desktop_properties:
            css_class += f"  {prefixed_class_name} {{\n"
            css_class += element_property_css_rule_generator.indent_text(
                element_css_rule_generator_utils.concat_css_properties(categorized_rules.desktop_properties), num_spaces=4
            )
            css_class += "  }\n"
        if categorized_rules.rich_text_font_desktop:
            # Font-related properties for rich text (base/mobile)
            # Apply these font related properties both on element and its children.
            if element_type in ["button", "link", "text"]:
                css_class += f"  {prefixed_class_name},\n  {prefixed_class_name} > *  {{\n"
            else:
                css_class += f"  {prefixed_class_name} > * {{\n"

            css_class += element_property_css_rule_generator.indent_text(
                element_css_rule_generator_utils.concat_css_properties(categorized_rules.rich_text_font_desktop), num_spaces=4
            )
            css_class += "  }\n"
        css_class += "}\n"

    final_css = ""

    if static_css is not None:
        final_css += static_css.strip() + "\n\n"

    final_css += css_class.strip()

    if additional_css is not None:
        final_css += "\n\n" + additional_css.strip()

    return final_css


def split_properties_basis_varies_across_blocks(element_properties) -> Tuple[List, List]:
    """
    Splits properties into section-level and block-level based on 'varies_across_blocks'.

    Args:
        element_properties: List of properties to be split.

    Returns:
        Tuple[List, List]: Two lists - section-level properties and block-level properties.
    """
    section_level_properties = []
    block_level_properties = []
    for property_info in element_properties:
        if property_info.shopify_schema_info.varies_across_blocks:
            block_level_properties.append(property_info)
        else:
            section_level_properties.append(property_info)
    return section_level_properties, block_level_properties


def get_font_property_variables_from_properties_list(element_id, element_info_properties):
    for element_property_info in element_info_properties:
        if 'font-family' in element_property_info.property_field_name or 'font-weight' in element_property_info.property_field_name:
            assert 'font-family|font-weight' in element_property_info.property_field_name
            
            does_property_differ_across_devices = element_property_info.styles_info.differ_across_devices
            assert does_property_differ_across_devices is not None
            device_list = element_property_schema_generation.get_device_list(does_property_differ_across_devices)
            
            variable_names = []
            for device in device_list:
                schema_open_field_name = element_property_schema_generation.generate_open_field_id_for_element_property_for_device(
                    element_id,
                    element_property_info,
                    device=device
                )
                variable_names.append(schema_open_field_name)
                

            return variable_names
   
    return None


def generate_font_render_snippet(liquid_variable_name, font_snippet_name = "main_local-font"):
    snippet = (
        "{%- assign font_variable = " + liquid_variable_name + " | split: '|' | first -%}\n"
        "{%- render '" + font_snippet_name + "', font_name: font_variable -%}"
    )
    return snippet


def generate_section_level_css(
    element_code_generation_config, 
    element_properties,
    class_prefix
) -> Tuple[str, str]:
    """
    Generates CSS for elements defined at the section level.

    Args:
        element_code_generation_config: The configuration object for the element.
        element_properties: The list of properties explicitly passed for the element.
        class_prefix: Prefix to add to the css class.

    Returns:
        Tuple[str, str]: The class name and the generated CSS string for the section level.
    """
    has_rich_text_content = does_element_have_rich_text_content(
        element_code_generation_config.element_info
    )

    categorized_rules = categorize_css_rules(
        element_id=element_code_generation_config.element_id,
        element_type=element_code_generation_config.element_info.element_type,
        element_properties=element_properties,
        section_settings_prefix="section.settings",
        has_rich_text_content=has_rich_text_content
    )

    section_level_class_name = element_css_rule_generator_utils.generate_class_name(
        element_code_generation_config.element_id,
        element_code_generation_config.element_info.element_type
    )

    css_string = build_css_class_string(
        element_class_name=section_level_class_name,
        element_type=element_code_generation_config.element_info.element_type,
        categorized_rules=categorized_rules,
        class_prefix=class_prefix,
        element_code_generation_config = element_code_generation_config
    )
    
    font_property_field_name = get_font_property_variables_from_properties_list(
        element_code_generation_config.element_id, 
        element_properties
    )
    if font_property_field_name is not None:
        assert len(font_property_field_name) == 1, "We dont expect font_property_field_name to change across devices"
        font_section_level_variable_name = "section.settings." + font_property_field_name[0]
        font_render_snippet = generate_font_render_snippet(
            font_section_level_variable_name, 
            font_snippet_name = "main_local-font"
        )
        css_string = font_render_snippet + "\n" + css_string

    return section_level_class_name, css_string


def generate_block_level_css(
        element_code_generation_config, 
        element_properties,
        class_prefix
    ) -> Tuple[str, str]:
    """
    Generates CSS for elements defined at the block level.

    Args:
        element_code_generation_config: The configuration object for the element.
        element_properties: The list of properties explicitly passed for the element.
        class_prefix: Prefix to add to the css class.

    Returns:
        Tuple[str, str]: The class name and the generated CSS string for the block level.
    """
    has_rich_text_content = does_element_have_rich_text_content(
        element_code_generation_config.element_info
    )

    categorized_rules = categorize_css_rules(
        element_id=element_code_generation_config.element_id,
        element_type=element_code_generation_config.element_info.element_type,
        element_properties=element_properties,
        section_settings_prefix="block.settings",
        has_rich_text_content=has_rich_text_content
    )

    block_css_class_name = element_css_rule_generator_utils.generate_block_class_name(
        element_code_generation_config.element_id,
        element_code_generation_config.element_info.element_type,
        element_code_generation_config.block_type
    )

    normalized_block_name = element_code_generation_config.block_type.strip().replace(" ", "_").lower()
    css_string = build_css_class_string(
        element_class_name=block_css_class_name,
        element_type=element_code_generation_config.element_info.element_type,
        categorized_rules=categorized_rules,
        class_prefix=class_prefix + " ." + normalized_block_name + "-{{ block.id }}",
        element_code_generation_config = element_code_generation_config
    )
    font_property_field_name = get_font_property_variables_from_properties_list(
        element_code_generation_config.element_id, 
        element_properties
    )
    if font_property_field_name is not None:
        assert len(font_property_field_name) == 1, "We dont expect font_property_field_name to change across devices"
        font_block_level_variable_name = "block.settings." + font_property_field_name[0]
        font_render_snippet = generate_font_render_snippet(
            font_block_level_variable_name, 
            font_snippet_name = "main_local-font"
        )
        css_string = font_render_snippet + "\n" + css_string
        
    if css_string.strip() != "":
        css_string = element_css_rule_generator_utils.wrap_in_liquid_loop_without_is_first(
            css_string, 
            element_code_generation_config.block_type
        )

    return block_css_class_name, css_string


def generate_css_for_element(
    element_code_generation_config, 
    class_prefix=".section-{{ section.id }}"
) -> Tuple[List[str], str]:
    """
    Generates CSS for a given element and returns a list of class names and the concatenated CSS string.

    Args:
        element_code_generation_config: Configuration for the element.
        class_prefix: The prefix to add to the css class.

    Returns:
        Tuple[List[str], str]: A list of class names and the complete CSS string.
    """
    css_class_names = []
    css_strings_output = ""
    element_type_mapped_to_css_classes = {}
    
    element_type = element_code_generation_config.element_info.element_type
    
    if not element_code_generation_config.is_element_inside_block:
        class_name, css_string = generate_section_level_css(
            element_code_generation_config, 
            element_code_generation_config.element_info.properties,
            class_prefix = class_prefix
        )
        css_class_names.append(class_name)
        css_strings_output = css_string
        element_type_mapped_to_css_classes[element_type] = [class_name]
    elif element_code_generation_config.is_element_inside_block and element_code_generation_config.should_css_be_defined_inside_block:
        class_name, css_string = generate_block_level_css(
            element_code_generation_config, 
            element_code_generation_config.element_info.properties,
            class_prefix = class_prefix
        )
        css_class_names.append(class_name)
        element_type_mapped_to_css_classes[element_type] = [class_name]
        css_strings_output = css_string
    elif element_code_generation_config.is_element_inside_block and not element_code_generation_config.should_css_be_defined_inside_block:
        section_level_properties, block_level_properties = split_properties_basis_varies_across_blocks(
            element_code_generation_config.element_info.properties
        )
        section_class_name, section_css_string = generate_section_level_css(
            element_code_generation_config, 
            section_level_properties,
            class_prefix = class_prefix
        )
        css_class_names.append(section_class_name)
        css_strings_output = section_css_string

        block_class_name, block_css_string = generate_block_level_css(
            element_code_generation_config, 
            block_level_properties,
            class_prefix = class_prefix
        )
        css_class_names.append(block_class_name)
        css_strings_output += "\n\n" + block_css_string   
        element_type_mapped_to_css_classes[element_type] = [section_class_name, block_class_name]
    else:
        assert False, "Unsupported configuration."        

    return css_class_names, css_strings_output, element_type_mapped_to_css_classes
