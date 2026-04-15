import json
from template_json_builder.code_generator.schema_generator.shopify_utils import local_assets_utils
from template_json_builder.models.schema_and_code.generation import section_creation
from typing import List
import os
from pathlib import Path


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

    Args:
        liquid_code (str): Original Liquid code string.
        css_assets (List[str]): List of CSS filenames.
        js_assets (List[str]): List of JS filenames.

    Returns:
        str: Updated Liquid code with asset tags.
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


def generate_snippet_include_with_style_tag(snippet_file):
    """
    Generates Liquid code to include a snippet using Shopify's {% style %} tag 
    and passes the section object as 'section: section'.

    Parameters:
    - snippet_file (str): The name of the snippet file (e.g., 'zefina_oct14_wwai_announcement_bar_element_css.liquid').

    Returns:
    - str: The Liquid code to include the snippet using the {% style %} tag with section as a parameter.
    """
    if not isinstance(snippet_file, str):
        raise ValueError("Snippet file name must be a string.")
    
    # Remove the .liquid extension
    snippet_name = snippet_file.rsplit('.', 1)[0]

    # Generate Liquid code with {% style %} tag
    return f"""
{{% style %}}
  {{% render '{snippet_name}', section: section %}}
{{% endstyle %}}
""".strip()


def generate_custom_css_with_style_tag(custom_css_string):
    """
    """
    if not isinstance(custom_css_string, str):
        raise ValueError("Custom css must be a string.")

    if custom_css_string.strip() == "":
        return ""
    
    # Generate Liquid code with {% style %} tag
    return f"""
{{% style %}}
{custom_css_string.strip()}
{{% endstyle %}}
""".strip()


def _get_wwai_core_css_content(asset_filename: str) -> str:
    """
    Reads a CSS file from the core_elements_css directory.

    Args:
        asset_filename (str): The name of the CSS file (e.g. 'wwai_base_style.css')

    Returns:
        str: The contents of the CSS file as a string.
    """
    base_dir = Path(__file__).resolve().parent
    css_path = base_dir.parent.parent / "code_generator/html_element_builder/builders/core_elements_css" / asset_filename

    if not css_path.exists():
        raise FileNotFoundError(f"CSS asset not found at: {css_path}")

    with open(css_path, "r") as file:
        return file.read().strip()
    

def _add_wwai_base_style_css(
        updated_liquid_code: str, 
        output_repo_path: str, 
        output_branch: str,
        bypass_check: bool
    ) -> str:
    wwai_base_style_asset_name = 'wwai_base_style.css'
    css_content = _get_wwai_core_css_content(wwai_base_style_asset_name)
    local_assets_utils.write_or_validate_file_from_branch(
        output_repo_path, 
        output_branch, 
        f"assets/{wwai_base_style_asset_name}", 
        css_content, 
        bypass_check= bypass_check
    )

    # Include at the top.
    base_css_line = "{{ 'wwai_base_style.css' | asset_url | stylesheet_tag: preload: true }}"
    return base_css_line + "\n" + updated_liquid_code



def write_shopify_schema_and_snippets(
    section_liquid_filename_to_section_output: dict[str, section_creation.SectionOutputData],
    section_prefix: str,
    output_repo_path: str,
    output_branch: str,
    bypass_check = False
) -> None:
    """
    Writes Shopify schema and snippet files for each section based on the provided mappings.

    Args:
        section_liquid_filename_to_section_output (dict): Mapping of setion liquidfilename to SectionOutputData.
        section_prefix (str): Prefix to use for section and snippet file names.
        output_repo_path (str): Path to the output repository.
        output_branch (str): Branch in the repository to write to.
    Returns:
        None
    """
    for _, section_output in section_liquid_filename_to_section_output.items():
        assert not section_output.html_code.is_element_inside_block
        assert section_output.html_code.element_type == 'section'

        # Get the liquid code for the elements in this section.
        updated_liquid_code = inject_css_js_tags_into_liquid(
            section_output.html_code.liquid_code,
            css_assets = section_output.html_code.css_assets,
            js_assets = section_output.html_code.js_assets
        )
        # Update the snippets, css and js code required to render this liquid code.
        for filename, content in section_output.html_code.snippets.items():
            local_assets_utils.write_or_validate_file_from_branch(output_repo_path, output_branch, f"snippets/{filename}.liquid", content, bypass_check= bypass_check)

        for filename, content in section_output.html_code.js_assets.items():
            local_assets_utils.write_or_validate_file_from_branch(output_repo_path, output_branch, f"assets/{filename}", content, bypass_check= bypass_check)

        for filename, content in section_output.html_code.css_assets.items():
            local_assets_utils.write_or_validate_file_from_branch(output_repo_path, output_branch, f"assets/{filename}", content, bypass_check= bypass_check)
        

        # Define output file names
        output_section_file = f"{section_prefix}_{section_output.section_liquid_filename}.liquid"
        output_snippet_file = f"{section_prefix}_{section_output.section_liquid_filename}_css.liquid"

        # Generate snippet include and custom CSS
        snippet_include = generate_snippet_include_with_style_tag(output_snippet_file)
        custom_css_content = generate_custom_css_with_style_tag(
            section_output.custom_css_definitions
        )

        # Generate final Liquid content
        final_liquid_content = (
            snippet_include
            + "\n"
            + "\n"
            + custom_css_content
            + "\n"
            + "\n"
            + updated_liquid_code
            + "\n"
            + "\n"
            + "\n{% schema %}\n"
            + json.dumps(section_output.section_schema.shopify_schema , indent=4)
            + "\n{% endschema %}\n"
        )

        # Add base css style.
        final_liquid_content = _add_wwai_base_style_css(
            final_liquid_content, 
            output_repo_path, 
            output_branch,
            bypass_check = bypass_check
        )

        # Log the output file paths
        print("Write snippet file to:", output_repo_path, output_branch, output_snippet_file)
        print("Write section file to:", output_repo_path, output_branch, output_section_file)

        # Write snippet and section files to the repository
        status1 = local_assets_utils.write_content_to_git_branch(
            output_repo_path,
            output_branch,
            f"snippets/{output_snippet_file}",
            section_output.css_definitions
        )
        assert status1, f"Failed to write snippet file: {output_snippet_file}"

        status2 = local_assets_utils.write_content_to_git_branch(
            output_repo_path,
            output_branch,
            f"sections/{output_section_file}",
            final_liquid_content
        )
        assert status2, f"Failed to write section file: {output_section_file}"
