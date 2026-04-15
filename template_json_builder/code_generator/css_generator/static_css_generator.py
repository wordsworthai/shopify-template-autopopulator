def generate_static_link_css(prefix: str) -> str:
    """
    Generates static CSS for link underline behavior using a given prefix.
    Example prefix: ".section-{{ section.id }} .link_section_class"

    Returns:
        str: CSS string
    """
    return f"""{prefix} {{
  display: inline-block;
  position: relative;
  text-decoration: none;
  transition: color 0.2s ease;
}}

{prefix}:hover {{
  text-decoration: none;
}}

{prefix}:focus,
{prefix}:focus-visible {{
  box-shadow: none;
  outline: none;
}}

{prefix}.wwai-underline-always::after,
{prefix}.wwai-underline-hover::after {{
  content: '';
  position: absolute;
  bottom: -2px;
  left: 0;
  width: 0;
  height: 1px;
  transform-origin: left;
  transition: width 0.3s ease;
}}

{prefix}.wwai-underline-always::after,
{prefix}.wwai-underline-hover:hover::after {{
  width: 100%;
}}
"""


def generate_static_button_css(prefix: str) -> str:
    return f"""{prefix} {{
  display: inline-block;
  cursor: pointer;
}}
"""
    

def generate_static_css(element_type: str, prefix: str) -> str:
    if element_type == "link":
        return generate_static_link_css(prefix)
    elif element_type == "button":
        return generate_static_button_css(prefix)
    else:
        return None