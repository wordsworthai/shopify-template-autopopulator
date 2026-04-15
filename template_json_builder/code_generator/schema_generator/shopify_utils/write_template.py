"""Write template to local filesystem."""
import os
import json
import shutil
from typing import Dict, Any, Union

from template_json_builder.code_generator.schema_generator.shopify_utils.shopify_asset_writer import Template, SectionJson

ASSETS_FOLDER = "assets/"
SECTIONS_FOLDER = "sections/"
SNIPPETS_FOLDER = "snippets/"
TEMPLATES_FOLDER = "templates/"
PAGE_TEMPLATE_PREFIX = "page."


def _get_asset_value(asset: Union[Dict, Any]) -> str:
    """Extract value from Asset (object or dict)."""
    if hasattr(asset, "value"):
        return asset.value
    if isinstance(asset, dict) and "value" in asset:
        return asset["value"]
    return str(asset)


def _deduplicate_assets(sections: list) -> Dict[str, Dict[str, Any]]:
    """Deduplicate CSS, JS, and snippet assets across sections."""
    css_assets = {}
    js_assets = {}
    snippet_assets = {}
    for section in sections:
        for name, asset in (section.css_files or {}).items():
            if name not in css_assets:
                css_assets[name] = asset
        for name, asset in (section.js_files or {}).items():
            if name not in js_assets:
                js_assets[name] = asset
        for name, asset in (section.snippets or {}).items():
            if name not in snippet_assets:
                snippet_assets[name] = asset
    return {"css": css_assets, "js": js_assets, "snippets": snippet_assets}


def _build_template_json(section_list: list) -> dict:
    """Build Shopify template JSON from section list."""
    template_content = {"sections": {}, "order": []}
    for index, section_json in enumerate(section_list):
        section_key = "main" if index == 0 else f"main-{index}"
        section_type = section_json.section_filename
        if section_type.endswith(".liquid"):
            section_type = section_type.replace(".liquid", "")
        vj = section_json.values_json
        template_content["sections"][section_key] = {
            "type": section_type,
            "settings": vj.settings if vj else {},
            "blocks": vj.block_settings if vj else {},
            "block_order": vj.block_order if vj else [],
        }
        template_content["order"].append(section_key)
    return template_content


def write_template_to_local_fs(template: Template, bundle_folder_filepath: str) -> None:
    """Write template sections, assets, and template JSON to local filesystem."""
    if os.path.exists(bundle_folder_filepath):
        print(f"Local theme folder exists. Cleaning sections/snippets/templates under {bundle_folder_filepath}")
        for subdir in ("sections", "snippets", "templates"):
            subdir_path = os.path.join(bundle_folder_filepath, subdir)
            if os.path.exists(subdir_path):
                shutil.rmtree(subdir_path, ignore_errors=True)

    os.makedirs(bundle_folder_filepath, exist_ok=True)
    os.makedirs(os.path.join(bundle_folder_filepath, ASSETS_FOLDER), exist_ok=True)
    os.makedirs(os.path.join(bundle_folder_filepath, SECTIONS_FOLDER), exist_ok=True)
    os.makedirs(os.path.join(bundle_folder_filepath, SNIPPETS_FOLDER), exist_ok=True)
    os.makedirs(os.path.join(bundle_folder_filepath, TEMPLATES_FOLDER), exist_ok=True)

    deduplicated = _deduplicate_assets(template.section_list)

    for filename, asset in deduplicated["css"].items():
        path = os.path.join(bundle_folder_filepath, ASSETS_FOLDER, filename)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(_get_asset_value(asset))

    for filename, asset in deduplicated["js"].items():
        path = os.path.join(bundle_folder_filepath, ASSETS_FOLDER, filename)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(_get_asset_value(asset))

    for filename, asset in deduplicated["snippets"].items():
        snippet_name = filename if filename.endswith(".liquid") else f"{filename}.liquid"
        path = os.path.join(bundle_folder_filepath, SNIPPETS_FOLDER, snippet_name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(_get_asset_value(asset))

    for section in template.section_list:
        path = os.path.join(bundle_folder_filepath, SECTIONS_FOLDER, section.section_filename)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(section.liquid_content)

    template_json = _build_template_json(template.section_list)
    template_path = os.path.join(
        bundle_folder_filepath, TEMPLATES_FOLDER, f"{PAGE_TEMPLATE_PREFIX}{template.template_filename}"
    )
    with open(template_path, "w") as f:
        json.dump(template_json, f, indent=2)
