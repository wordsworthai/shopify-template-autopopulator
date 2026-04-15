"""Default HTML embed content generator for maps, YouTube, etc."""

from template_json_builder.models.autopop_dataclasses.prompt_spec.prompt_dataclasses import (
    ContentAgentHtmlInputModel,
    ContentAgentHtmlOutputModel,
    ContentAgentHtmlEntry,
)

DEFAULT_MAP_EMBED = (
    '<iframe width="100%" height="650px" frameborder="0" style="border:0" src="https://www.google.com/maps/embed/v1/place?key=AIzaSyB2NIWI3Tv9iDPrlnowr_0ZqZWoAQydKJU&q=Space%20Needle%2C%20Broad%20Street%2C%20Seattle%2C%20WA%2C%20USA&maptype=roadmap" allowfullscreen></iframe>'
)


def build_html_content_from_placeholder(
    inp: ContentAgentHtmlInputModel,
    default_embed_html: str = DEFAULT_MAP_EMBED,
) -> ContentAgentHtmlOutputModel:
    """
    Generates ContentAgentHtmlOutputModel by filling each HTML element with
    a placeholder embed (e.g. default Google Maps iframe).
    """
    mappings = [
        ContentAgentHtmlEntry(
            element_id=el.element_id,
            block_type=el.block_type,
            block_index=el.block_index,
            embed_html=default_embed_html,
        )
        for el in inp.element_info
    ]
    return ContentAgentHtmlOutputModel(mappings=mappings)
