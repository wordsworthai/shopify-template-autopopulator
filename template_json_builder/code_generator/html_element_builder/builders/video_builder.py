from template_json_builder.code_generator.html_element_builder import element_builder_utils
from template_json_builder.code_generator.html_element_builder import element_builder_constants
from pathlib import Path
from template_json_builder.models.schema_and_code import ElementLevelLiquidCode

def generate_video_html(
    video_src_desktop_var: str, 
    video_src_mobile_var: str,
    video_poster_desktop_var,
    video_poster_mobile_var,
    autoplay_var: str,
    show_controls_var: str,
    default_mute_var: str,
    default_loop_var: str,
    default_click_var: str,
    class_name: str,
    element_id: str,
    block_type: str,
    video_aria_label_var: str,
    asset_mapper=None
) -> ElementLevelLiquidCode:
    """
    Generates Liquid code and asset content for a video player element.

    Returns:
        ElementLevelLiquidCode with snippet, JS and CSS file contents.
    """
    base_dir = Path(__file__).resolve().parent

    # Try to get assets from asset mapper first, then fallback to file system
    snippet_content = None
    css_content = None
    js_content = None
    
    if asset_mapper:
        snippet_content = asset_mapper.get_asset_content("main_video.liquid")
        css_content = asset_mapper.get_asset_content("wwai-video-player.css")
        js_content = asset_mapper.get_asset_content("wwai-video-player.js")
    
    # Fallback to file system if not found in asset mapper
    snippet_path = base_dir / "core_element_snippet_renders" / "main_video.liquid"
    css_path = base_dir / "core_elements_css" / "wwai-video-player.css"
    js_path = base_dir / "core_elements_js" / "wwai-video-player.js"

    # Read the snippet
    if snippet_content is None:
        if not snippet_path.exists():
            raise FileNotFoundError(f"Snippet file not found: {snippet_path}")
        with open(snippet_path, "r") as f:
            snippet_content = f.read()

    # Read the CSS
    if css_content is None:
        if not css_path.exists():
            raise FileNotFoundError(f"CSS file not found: {css_path}")
        with open(css_path, "r") as f:
            css_content = f.read()

    # Read the JS
    if js_content is None:
        if not js_path.exists():
            raise FileNotFoundError(f"JS file not found: {js_path}")
        with open(js_path, "r") as f:
            js_content = f.read()

    block_type_liquid = "'" + block_type + "'" if block_type is not None else "'wwai_base_settings'"
    block_index_liquid = "forloop.index0" if block_type is not None else "-1"

    is_block_context = block_type is not None 
    # Construct star_id: "{{ 'element-id' | append: '-' | append: block.id }}"
    video_id_liquid = (
        f"'{element_id}' | append: '-' | append: block.id"
        if is_block_context else
        f"'{element_id}' | append: '-' | append: section.id"
    )

    # Construct the Liquid code render call
    liquid_code = (
        "{% assign id_var = " + video_id_liquid + " %}\n"
        "{%- render 'main_video',\n"
        "   video: " + video_src_desktop_var + ",\n"
        "   mobile_video: " + video_src_mobile_var + ",\n"
        "   poster: " + video_poster_desktop_var + ",\n"
        "   mobile_poster: " + video_poster_mobile_var + ",\n"
        "   click: " + default_click_var + ",\n"
        "   autoplay: " + autoplay_var + ",\n"
        "   loop: " + default_loop_var + ",\n"
        "   mute: " + default_mute_var + ",\n"
        "   controls: " + show_controls_var + ",\n"
        "   vid_class: '" + class_name + "',\n"
        "   aria_label: " + video_aria_label_var + ",\n"
        "   preload: '" + 'metadata' + "',\n"
        "   id: id_var,\n"
        "   element_id: '" + element_id + "',\n"
        "   block_type: " + block_type_liquid + ",\n"
        "   block_index: " + block_index_liquid + "\n"
        "-%}"
    )

    return ElementLevelLiquidCode(
        liquid_code=liquid_code,
        snippets={"main_video": snippet_content},
        js_assets={"wwai-video-player.js": js_content},
        css_assets={"wwai-video-player.css": css_content}
    )


def create_element(element_code_generation_config, class_names, asset_mapper=None):
    """
    Generates the HTML for a video element based on the element code generation config and class names.

    Parameters:
        element_code_generation_config (object): Configuration object containing HTML attribute variables.
        class_names (list): List of CSS class names to apply to the video element.

    Returns:
        str: The generated HTML string for the video element.

    Raises:
        KeyError: If required variables are missing in the configuration.
        ValueError: If class_names is empty.
    """
    # Validate class_names
    if not class_names:
        raise ValueError("Class names list cannot be empty.")

    # Fetch HTML attribute variables
    html_attribute_var_mapping = element_builder_utils.get_html_attribute_variables(
        element_code_generation_config
    )

    # Extract video attribute variables
    video_src_desktop_var = html_attribute_var_mapping[element_builder_constants.VIDEO_SRC_DESKTOP_VAR_LABEL]
    video_src_mobile_var = html_attribute_var_mapping[element_builder_constants.VIDEO_SRC_MOBILE_VAR_LABEL]
    video_poster_desktop_var = html_attribute_var_mapping[element_builder_constants.VIDEO_POSTER_DESKTOP_VAR_LABEL]
    video_poster_mobile_var = html_attribute_var_mapping[element_builder_constants.VIDEO_POSTER_MOBILE_VAR_LABEL]

    autoplay_var = html_attribute_var_mapping[element_builder_constants.VIDEO_AUTOPLAY_VAR_LABEL]
    show_controls_var = html_attribute_var_mapping[element_builder_constants.VIDEO_SHOW_CONTROLS_VAR_LABEL]
    default_mute_var = html_attribute_var_mapping[element_builder_constants.VIDEO_DEFAULT_MUTE_VAR_LABEL]
    default_loop_var = html_attribute_var_mapping[element_builder_constants.VIDEO_DEFAULT_LOOP_VAR_LABEL]
    default_click_var = html_attribute_var_mapping[element_builder_constants.VIDEO_DEFAULT_CLICK_VAR_LABEL]

    # Ada compliance related variables.
    video_aria_label_var = html_attribute_var_mapping.get(
        element_builder_constants.VIDEO_ARIA_LABEL_VAR_LABEL
    )
    if not video_aria_label_var:
        raise KeyError(f"Video aria label var '{element_builder_constants.VIDEO_ARIA_LABEL_VAR_LABEL}' not found.")

    # Concatenate class names
    concat_class_name = " ".join(class_names)

    # Generate and return the video HTML
    return generate_video_html(
        video_src_desktop_var, 
        video_src_mobile_var,
        video_poster_desktop_var,
        video_poster_mobile_var,
        autoplay_var, 
        show_controls_var, 
        default_mute_var, 
        default_loop_var, 
        default_click_var,
        concat_class_name,
        element_id = element_code_generation_config.element_id,
        block_type = element_code_generation_config.block_type,
        video_aria_label_var = video_aria_label_var,
        asset_mapper = asset_mapper
    )