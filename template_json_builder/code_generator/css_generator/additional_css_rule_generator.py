from template_json_builder.code_generator.html_element_builder import element_builder_utils
from template_json_builder.code_generator.html_element_builder import element_builder_constants


def generate_addtional_link_css(element_code_generation_config, prefixed_class_name):
    html_attributes = element_builder_utils.get_html_attribute_variables(element_code_generation_config)
    link_underline_color = html_attributes[element_builder_constants.LINK_UNDERLINE_COLOR]
    
    return f"""{prefixed_class_name}.wwai-underline-always::after,
{prefixed_class_name}.wwai-underline-hover::after {{
  background: {{{{ {link_underline_color} }}}};
}}"""



def generate_addtional_css(element_type, element_code_generation_config, prefixed_class_name):
    if element_type == "link":
        return generate_addtional_link_css(element_code_generation_config, prefixed_class_name)
    else:
        return None