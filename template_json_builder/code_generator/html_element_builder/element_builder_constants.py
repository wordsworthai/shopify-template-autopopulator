from template_json_builder.code_generator.schema_generator import element_property_schema_generation

# Device constants
MOBILE_LABEL = element_property_schema_generation.MOBILE
DESKTOP_LABEL = element_property_schema_generation.DESKTOP
EMPTY_LABEL = ""

############# Builder specific constants #############
# Button builder constants
BUTTON_TEXT_CONTENT_VAR_LABEL = "text-content"
BUTTON_LINK_VAR_LABEL = "href"

# Outer container builder constants
OUTER_CONTAINER_FULL_WIDTH_LAYOUT_VAR_LABEL = "full_width_layout"

# Ada compliance related constants
# Button aria label
BUTTON_ARIA_LABEL_VAR_LABEL = "aria_label"


# Image container builder constants
IMAGE_SRC_VAR_LABEL = "src"
IMAGE_WIDTH_VAR_LABEL = "width"
IMAGE_HEIGHT_VAR_LABEL = "height"
IMAGE_LAZY_LOADING_VAR_LABEL = "lazy-loading"
IMAGE_FETCH_PRIORTY_VAR_LABEL = "fetch-priority"

# Ada compliance related constants
# Image alt text
IMAGE_ALT_TEXT_VAR_LABEL = "alt"

# Link container builder constants
LINK_TEXT_CONTENT_VAR_LABEL = "text-content"
LINK_HREF_VAR_LABEL = "href"
LINK_UNDERLINE_VAR_LABEL = "underline"
LINK_UNDERLINE_COLOR = "underline_color"

# Ada compliance related constants
# Link aria label
LINK_ARIA_LABEL_VAR_LABEL = "aria_label"

# Text builder constants
TEXT_CONTENT_VAR_LABEL = "text-content"

# Ada compliance related constants
# Text heading level
TEXT_HEADING_LEVEL_VAR_LABEL = "heading_level"


# Video builder constants
VIDEO_SRC_DESKTOP_VAR_LABEL = "src-desktop"
VIDEO_SRC_MOBILE_VAR_LABEL = "src-mobile"
VIDEO_POSTER_DESKTOP_VAR_LABEL = "poster-desktop"
VIDEO_POSTER_MOBILE_VAR_LABEL = "poster-mobile"

VIDEO_AUTOPLAY_VAR_LABEL = "autoplay"
VIDEO_SHOW_CONTROLS_VAR_LABEL = "show_controls"
VIDEO_DEFAULT_MUTE_VAR_LABEL = "default_mute"
VIDEO_DEFAULT_LOOP_VAR_LABEL = "default_loop"
VIDEO_DEFAULT_CLICK_VAR_LABEL = "default_click"

# Ada compliance related constants
# Video aria label
VIDEO_ARIA_LABEL_VAR_LABEL = "aria_label"


# Star builder constants
STAR_RATING_VAR_LABEL = "rating"


STAR_CUSTOM_SVG_VAR_LABEL = "custom_svg"
STAR_CUSTOM_SVG_URL_VAR_LABEL = "custom_svg_url"
STAR_CUSTOM_HALF_SVG_VAR_LABEL = "custom_half_svg"
STAR_CUSTOM_HALF_SVG_URL_VAR_LABEL = "custom_half_svg_url"
STAR_CUSTOM_EMPTY_SVG_VAR_LABEL = "custom_empty_svg"
STAR_CUSTOM_EMPTY_SVG_URL_VAR_LABEL = "custom_empty_svg_url"
STAR_FILL_COLOR_VAR_LABEL = "fill"
# Used in cases when the half star / remaining part has a different color than the original.
STAR_STOP_FILL_COLOR_VAR_LABEL = "stop_fill"

# CSS PROPERTIES
STAR_STROKE = "stroke"
STAR_WIDTH = "width"
STAR_HEIGHT = "height"


# Icon builder constants
ICON_SRC_SVG_TEXT = "svg_text"
ICON_SRC_URL = "url"
ICON_WIDTH = "width"
ICON_HEIGHT = "height"

# Ada compliance related constants
# Icon aria label
ICON_ALT_TEXT_VAR_LABEL = "alt"

# Input and text area builder constants
INPUT_NAME_VAR_LABEL = "name"
INPUT_PLACEHOLDER_VAR_LABEL = "placeholder"
INPUT_ARIA_LABEL_VAR_LABEL = "aria-label"
INPUT_IS_REQUIRED_VAR_LABEL = "is_required"
INPUT_TYPE_VAR_LABEL = "type"
INPUT_MINLENGTH_VAR_LABEL = "minlength"
INPUT_NUM_ROWS_VAR_LABEL = "num_rows"
INPUT_LAYOUT_SPAN_VAR_LABEL = "layout_span"

# Checkbox builder constants
CHECKBOX_NAME_VAR_LABEL = "name"
CHECKBOX_IS_REQUIRED_VAR_LABEL = "is_required"
CHECKBOX_ARIA_LABEL_VAR_LABEL = "aria-label"
CHECKBOX_LABEL_TEXT_VAR_LABEL = "label_text"
CHECKBOX_LAYOUT_SPAN_VAR_LABEL = "layout_span"

# Dropdown builder constants
DROPDOWN_NAME_VAR_LABEL = "name"
DROPDOWN_ARIA_LABEL_VAR_LABEL = "aria-label"
DROPDOWN_PLACEHOLDER_VAR_LABEL = "placeholder"
DROPDOWN_IS_REQUIRED_VAR_LABEL = "is_required"
DROPDOWN_OPTIONS_VAR_LABEL = "options"
DROPDOWN_LAYOUT_SPAN_VAR_LABEL = "layout_span"

# HTML builder constants
HTML_LINK_VAR_LABEL = "link"
HTML_ARIA_LABEL_VAR_LABEL = "aria-label"

#Form builder constants
FORM_TYPE_VAR_LABEL = "type"