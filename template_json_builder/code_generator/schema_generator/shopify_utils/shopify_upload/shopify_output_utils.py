import json
import copy
from typing import List, Dict, Optional
from pathlib import Path

from template_json_builder.models.schema_and_code.shopify_section import (
    Section,
    SectionDefinition,
    SectionContent,
    Asset,
    SectionTemplateJSON,
    AssetMapping,
)
from template_json_builder.models.schema_and_code.generation.section_creation import SectionOutputData
from template_json_builder.code_generator.template_json_generator import section_dummy_template_json_creation
from template_json_builder.code_generator.schema_generator.shopify_utils.shopify_asset_writer import SectionJson, BundledSectionTemplateJSON


def inject_css_js_tags_into_liquid(
    liquid_code: str,
    css_assets: List[str],
    js_assets: List[str]
) -> str:
    """
    Injects CSS and JS asset import tags into Liquid code using string concat
    to avoid conflict with Liquid's curly brace syntax.
    - CSS tags go at the top.
    - JS tags go at the bottom.
    """
    css_lines = ["{{ '" + css + "' | asset_url | stylesheet_tag }}" for css in css_assets]
    js_lines = ["<script src=\"{{ '" + js + "' | asset_url }}\" defer></script>" for js in js_assets]
    css_block = "\n".join(css_lines)
    js_block = "\n".join(js_lines)
    parts = []
    if css_block:
        parts.append(css_block)
    parts.append(liquid_code.strip())
    if js_block:
        parts.append(js_block)
    return "\n\n".join(parts)


def generate_snippet_include_with_style_tag(snippet_file: str) -> str:
    """Generates Liquid code to include a snippet using Shopify's {% style %} tag."""
    if not isinstance(snippet_file, str):
        raise ValueError("Snippet file name must be a string.")
    snippet_name = snippet_file.rsplit('.', 1)[0]
    return f"""
{{% style %}}
  {{% render '{snippet_name}', section: section %}}
{{% endstyle %}}
""".strip()


def generate_custom_css_with_style_tag(custom_css_string: str) -> str:
    """Generates Liquid code for custom CSS."""
    if not isinstance(custom_css_string, str):
        raise ValueError("Custom css must be a string.")
    if custom_css_string.strip() == "":
        return ""
    return f"""
{{% style %}}
{custom_css_string.strip()}
{{% endstyle %}}
""".strip()


def get_wwai_core_css_content(asset_filename: str) -> str:
    """Reads a CSS file from the core_elements_css directory."""
    base_dir = Path(__file__).resolve().parent
    # base_dir.parent.parent.parent = code_generator/
    css_path = base_dir.parent.parent.parent / "html_element_builder/builders/core_elements_css" / asset_filename
    if not css_path.exists():
        raise FileNotFoundError(f"CSS asset not found at: {css_path}")
    with open(css_path, "r") as file:
        return file.read().strip()


def add_and_fetch_wwai_base_style_css(updated_liquid_code: str) -> tuple:
    """Add wwai base style and return (liquid_code, css_mapping)."""
    wwai_base_style_asset_name = 'wwai_base_style.css'
    css_content = get_wwai_core_css_content(wwai_base_style_asset_name)
    base_css_line = "{{ 'wwai_base_style.css' | asset_url | stylesheet_tag: preload: true }}"
    return base_css_line + "\n" + updated_liquid_code, {'wwai_base_style.css': css_content}


def wrap_assets(raw_mapping: Dict[str, str], content_type: str) -> Dict[str, Asset]:
    """Wrap raw string mapping into Asset objects."""
    return {
        filename: Asset(key=filename, content_type=content_type, value=content)
        for filename, content in raw_mapping.items()
    }


def build_single_section(
    section_output: SectionOutputData,
    snippet_mapping: Optional[Dict] = None,
    brand_font_snippet_include: str = ""
) -> Section:
    """Build a Section from SectionOutputData."""
    section_name = section_output.section_schema.shopify_schema['name']
    updated_liquid_code = inject_css_js_tags_into_liquid(
        section_output.html_code.liquid_code,
        css_assets=list(section_output.html_code.css_assets.keys()),
        js_assets=list(section_output.html_code.js_assets.keys())
    )
    css_snippet_filename = f"{section_output.section_liquid_filename}_css.liquid"
    snippet_include = generate_snippet_include_with_style_tag(css_snippet_filename)
    custom_css = generate_custom_css_with_style_tag(section_output.custom_css_definitions)
    final_liquid_content, wwai_base_style_css_mapping = add_and_fetch_wwai_base_style_css(
        brand_font_snippet_include + "\n" + snippet_include + "\n" + custom_css + "\n" + updated_liquid_code
    )
    css_assets = dict(section_output.html_code.css_assets)
    css_assets.update(wwai_base_style_css_mapping)

    snippets = {}
    for key, value in section_output.html_code.snippets.items():
        snippets[key + ".liquid" if not key.endswith(".liquid") else key] = value
    snippets[css_snippet_filename] = section_output.css_definitions
    if snippet_mapping:
        snippets.update(snippet_mapping)

    liquid_schema = section_output.section_schema.shopify_schema.copy()
    section_id_to_schema_mapping = {
        section_output.section_liquid_filename: section_output.section_schema
    }
    template_json_str = section_dummy_template_json_creation.generate_template_json_from_mapping(
        section_id_to_schema_mapping,
        use_dummy_values=True
    )
    template_json = json.loads(template_json_str)
    section_template_data = template_json["sections"][section_output.section_liquid_filename]

    return Section(
        definition=SectionDefinition(
            shop_url='',
            theme_id='',
            section_name=section_name,
            section_filename=f"{section_output.section_liquid_filename}.liquid"
        ),
        content=SectionContent(
            liquid_file_content=final_liquid_content,
            liquid_schema=liquid_schema,
            css_files=wrap_assets(css_assets, content_type="text/css"),
            js_files=wrap_assets(section_output.html_code.js_assets, content_type="application/javascript"),
            snippets=wrap_assets(snippets, content_type="text/x-liquid"),
            section_custom_css=[]
        ),
        reference_template_json=SectionTemplateJSON(
            section_id=section_output.section_liquid_filename,
            section_index=0,
            section_type=section_template_data["type"],
            settings=section_template_data,
            asset_mapping=AssetMapping(images={}, videos={}, products={})
        )
    )


def convert_section_to_section_json(
    section: Section,
    bundled_template_json: Optional[BundledSectionTemplateJSON] = None
) -> SectionJson:
    """Convert Section to SectionJson for writer."""
    def _convert_assets_to_dict(assets: Dict[str, Asset]) -> Dict[str, Any]:
        return {key: asset.model_dump() for key, asset in assets.items()}

    liquid_content = (
        section.content.liquid_file_content
        + "\n"
        + "{% schema %}"
        + "\n"
        + json.dumps(section.content.liquid_schema, indent=4)
        + "\n"
        + "{% endschema %}"
    )

    # Build values_json from reference_template_json if not provided
    values_json = bundled_template_json
    if values_json is None and section.reference_template_json:
        ref = section.reference_template_json
        st = ref.settings if isinstance(ref.settings, dict) else {}
        values_json = BundledSectionTemplateJSON(
            section_index=ref.section_index,
            settings=st.get("settings", {}),
            block_settings=st.get("blocks", {}),
            block_order=st.get("block_order", []),
            section_id=ref.section_id,
        )

    return SectionJson(
        section_filename=section.definition.section_filename,
        liquid_content=liquid_content,
        css_files=_convert_assets_to_dict(section.content.css_files),
        js_files=_convert_assets_to_dict(section.content.js_files),
        snippets=_convert_assets_to_dict(section.content.snippets),
        values_json=values_json
    )
