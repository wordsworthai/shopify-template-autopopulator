"""
Utility functions for running ipsum lorem agent modules.
This module centralizes all agent module operations for better organization and maintainability.
"""
from typing import Dict, Any
from template_json_builder.models.schema_and_code.element_level_properties import AutopopulationModuleTypes
from template_json_builder.autopopulation.autopopulators.graph_state import AutopopulationImmutableState

from template_json_builder.ipsum_lorem_agents.agent_utils import (
    content_agent_utils, media_agent_utils, product_agent_utils, 
    container_color_agent_utils, element_color_agent_utils, 
    semantic_name_agent_utils
)

from template_json_builder.ipsum_lorem_agents.default_content_provider import (
    content_generator,
    media_generator,
    product_generator,
    html_content_generator,
)
from template_json_builder.ipsum_lorem_agents.default_content_provider.container_color_recommendation import autopopulate_section_backgrounds
from template_json_builder.ipsum_lorem_agents.default_content_provider.background_conditioned_button_color_recommendation import autopopulate_button_variants_for_backgrounds
from template_json_builder.ipsum_lorem_agents.default_content_provider.background_conditioned_text_color_recommendation import (
    autopopulate_text_variants_for_backgrounds,
    autopopulate_input_variants_for_backgrounds,
)
from template_json_builder.ipsum_lorem_agents.default_content_provider.background_conditioned_misc_color_recommendation import autopopulate_misc_variants_for_backgrounds
from template_json_builder.ipsum_lorem_agents.default_content_provider.semantic_name_inference import infer_semantic_names
import logging
logger = logging.getLogger(__name__)

def build_variation_config(seed: int = 42):
    return {
            "enabled": False,
            "profile": "base",
            "seed": seed,
            "text": {"vary_lengths": False},
            "image": {"dimensions": []},
            "video": {"dimensions": []},
            "product": {"vary_fields": False},
    }

def container_color_agent_module(
    imm: AutopopulationImmutableState, 
    agents_output: Dict[str, Any], 
    agents_input: Dict[str, Any]
):
    module_name = AutopopulationModuleTypes.CONTAINER_COLOR.value
    inp = container_color_agent_utils.build_container_color_agent_input(imm=imm)
    output = autopopulate_section_backgrounds(inp)
    agents_input[module_name] = inp.model_dump()
    agents_output[module_name] = output.model_dump()


def text_color_agent_module(
    imm: AutopopulationImmutableState,
    agents_output: Dict[str, Any],
    agents_input: Dict[str, Any],
    mode: str = "parent_contrast"  # "parent_contrast" or "random_element"
):
    """Run text color agent (includes TEXT, CHECKBOX, LINK via module_splitter routing)."""
    module_name = AutopopulationModuleTypes.ELEMENT_TEXT_COLOR.value

    inp = element_color_agent_utils.build_element_color_agent_input(
        imm=imm,
        module_name=module_name,
        agents_output=agents_output,
        allow_random_color=True
    )

    output = autopopulate_text_variants_for_backgrounds(inp, mode=mode)

    agents_input[module_name] = inp.model_dump()
    agents_output[module_name] = output.model_dump()


def button_color_agent_module(
    imm: AutopopulationImmutableState, 
    agents_output: Dict[str, Any], 
    agents_input: Dict[str, Any],
    mode: str = "parent_contrast"  # "parent_contrast" or "random_element"
):
    module_name = AutopopulationModuleTypes.ELEMENT_BUTTON_COLOR.value
    inp = element_color_agent_utils.build_element_color_agent_input(
        imm=imm, 
        module_name=module_name, 
        agents_output=agents_output,
        allow_random_color=True
    )
    output = autopopulate_button_variants_for_backgrounds(inp, mode=mode)
    agents_input[module_name] = inp.model_dump()
    agents_output[module_name] = output.model_dump()


def misc_color_agent_module(
    imm: AutopopulationImmutableState, 
    agents_output: Dict[str, Any], 
    agents_input: Dict[str, Any],
    mode: str = "parent_contrast"  # "parent_contrast" or "random_element"
):
    module_name = AutopopulationModuleTypes.ELEMENT_MISC_COLOR.value
    inp = element_color_agent_utils.build_element_color_agent_input(
        imm=imm, 
        module_name=module_name, 
        agents_output=agents_output,
        allow_random_color=True
    )
    output = autopopulate_misc_variants_for_backgrounds(inp, mode=mode)
    agents_input[module_name] = inp.model_dump()
    agents_output[module_name] = output.model_dump()


def input_color_agent_module(
    imm: AutopopulationImmutableState,
    agents_output: Dict[str, Any],
    agents_input: Dict[str, Any],
    mode: str = "parent_contrast"  # "parent_contrast" or "random_element"
):
    """Run input color agent module (input, checkbox, dropdown)."""
    module_name = AutopopulationModuleTypes.ELEMENT_INPUT_COLOR.value
    inp = element_color_agent_utils.build_element_color_agent_input(
        imm=imm,
        module_name=module_name,
        agents_output=agents_output,
        allow_random_color=True
    )
    output = autopopulate_input_variants_for_backgrounds(inp, mode=mode)
    agents_input[module_name] = inp.model_dump()
    agents_output[module_name] = output.model_dump()


def semantic_name_agent_module(
    imm: AutopopulationImmutableState, 
    agents_output: Dict[str, Any], 
    agents_input: Dict[str, Any]
):
    module_name = AutopopulationModuleTypes.SEMANTIC_NAME.value
    inp = semantic_name_agent_utils.build_semantic_name_agent_input(
        imm=imm
    )   
    output = infer_semantic_names(inp)
    agents_input[module_name] = inp.model_dump()
    agents_output[module_name] = output.model_dump()



def content_text_agent_module(
    imm: AutopopulationImmutableState, 
    agents_output: Dict[str, Any], 
    agents_input: Dict[str, Any],
    *,
    variation_config: Dict[str, Any] | None = None
):  
    """Run content text agent module for all sections."""
    module_name = AutopopulationModuleTypes.CONTENT_TEXT.value
    for section_id in imm.agents_context.sections.keys():
        agent_input = content_agent_utils.section_specific_content_text_module(
            imm, 
            section_id=section_id,
            data_context=""
        )
        agent_output = content_generator.build_content_from_lorem(
            agent_input, 
            base_seed=variation_config.get("seed") if variation_config else 42,
            vary_lengths=bool(variation_config and variation_config.get("text", {}).get("vary_lengths")),
            variation_config=variation_config
        )
        if module_name not in agents_output:
            agents_output[module_name] = {}
            agents_input[module_name] = {}
        
        agents_output[module_name][section_id] = agent_output.model_dump()
        agents_input[module_name][section_id] = agent_input.model_dump()


def content_image_agent_module(
    imm: AutopopulationImmutableState, 
    data_context: Dict[str, Any],
    brand_url: str,
    entity_url: str,
    agents_output: Dict[str, Any],
    agents_input: Dict[str, Any],
    *,
    variation_config: Dict[str, Any] | None = None
):
    """Run content image agent module for all sections."""
    module_name = AutopopulationModuleTypes.CONTENT_IMAGE.value
    for section_id in imm.agents_context.sections.keys():
        agent_input = media_agent_utils.section_specific_content_media_module(
            imm, 
            section_id=section_id,
            data_context=data_context,
            module_name=AutopopulationModuleTypes.CONTENT_IMAGE.value,
            brand_url=brand_url,
            entity_url=entity_url,          
        )
        agent_output = media_generator.autopopulate_section_images(
            agent_input,
            variation_config=variation_config
        )
        if module_name not in agents_output:
            agents_output[module_name] = {}
            agents_input[module_name] = {}
        
        agents_output[module_name][section_id] = agent_output.model_dump()
        agents_input[module_name][section_id] = agent_input.model_dump()


def content_video_agent_module(
    imm: AutopopulationImmutableState, 
    data_context: Dict[str, Any],
    brand_url: str,
    entity_url: str,
    agents_output: Dict[str, Any],
    agents_input: Dict[str, Any],
    *,
    variation_config: Dict[str, Any] | None = None
):
    """Run content video agent module for all sections."""
    module_name = AutopopulationModuleTypes.CONTENT_VIDEO.value
    for section_id in imm.agents_context.sections.keys():
        agent_input = media_agent_utils.section_specific_content_media_module(
            imm, 
            section_id=section_id,
            data_context=data_context,
            module_name=AutopopulationModuleTypes.CONTENT_VIDEO.value,
            brand_url=brand_url,
            entity_url=entity_url,          
        )
        agent_output = media_generator.autopopulate_section_videos(
            agent_input,
            variation_config=variation_config
        )
        if module_name not in agents_output:
            agents_output[module_name] = {}
            agents_input[module_name] = {}
        
        agents_output[module_name][section_id] = agent_output.model_dump()
        agents_input[module_name][section_id] = agent_input.model_dump()


def content_product_agent_module(
    imm: AutopopulationImmutableState,
    data_context: Dict[str, Any],
    agents_output: Dict[str, Any],
    agents_input: Dict[str, Any],
    *,
    variation_config: Dict[str, Any] | None = None
):
    """Run content product agent module for all sections."""
    module_name = AutopopulationModuleTypes.CONTENT_PRODUCT.value
    for section_id in imm.agents_context.sections.keys():
        agent_input = product_agent_utils.section_specific_product_module(
            imm, 
            section_id=section_id,
            data_context=data_context
        )
        agent_output = product_generator.autopopulate_products(
            agent_input,
            vary_fields=bool(variation_config and variation_config.get("product", {}).get("vary_fields")),
            variation_config=variation_config
        )
        if module_name not in agents_output:
            agents_output[module_name] = {}
            agents_input[module_name] = {}
        
        agents_output[module_name][section_id] = agent_output.model_dump()
        agents_input[module_name][section_id] = agent_input.model_dump()


def content_html_agent_module(
    imm: AutopopulationImmutableState,
    agents_output: Dict[str, Any],
    agents_input: Dict[str, Any],
):
    """Run content HTML agent module for all sections with HTML elements.

    Uses build_html_content_from_placeholder. Only populates sections that have
    HTML elements; sections without HTML are skipped (populator falls back to copy).
    """
    module_name = AutopopulationModuleTypes.CONTENT_HTML.value
    for section_id in imm.agents_context.sections.keys():
        section_context = imm.agents_context.sections[section_id]
        if module_name not in section_context.section_module_level_context:
            continue

        agent_input = content_agent_utils.section_specific_content_html_module(
            imm, section_id=section_id
        )
        if not agent_input.element_info:
            continue

        agent_output = html_content_generator.build_html_content_from_placeholder(
            agent_input
        )

        if module_name not in agents_output:
            agents_output[module_name] = {}
            agents_input[module_name] = {}
        agents_output[module_name][section_id] = agent_output.model_dump()
        agents_input[module_name][section_id] = agent_input.model_dump()


def run_content_agent_modules(
    imm,
    agents_output,
    agents_input,
    data_context,
    brand_url,
    entity_url,
):
    """
    Run all content agent modules for text, image, video, and product content.
    
    Args:
        imm: Input mapping object
        agents_output: Agents output object
        agents_input: Agents input object
        data_context: Data context for agents
        brand_url: Brand URL for data context
        entity_url: Entity URL for data context
    """
    logger.info("📝 Running content agent modules (using existing agents)...")
    variation_config = build_variation_config()
    
    # Content modules: Call local agent functions
    content_text_agent_module(
        imm=imm, 
        agents_output=agents_output, 
        agents_input=agents_input,
        variation_config=variation_config
    )
    content_image_agent_module(
        imm=imm,
        data_context=data_context,
        brand_url=brand_url,
        entity_url=entity_url,
        agents_output=agents_output,
        agents_input=agents_input,
        variation_config=variation_config
    )
    content_video_agent_module(
        imm=imm,
        data_context=data_context,
        brand_url=brand_url,
        entity_url=entity_url,
        agents_output=agents_output,
        agents_input=agents_input,
        variation_config=variation_config
    )
    content_product_agent_module(
        imm=imm,
        data_context=data_context,
        agents_output=agents_output,
        agents_input=agents_input,
        variation_config=variation_config
    )
    content_html_agent_module(
        imm=imm,
        agents_output=agents_output,
        agents_input=agents_input,
    )


def run_all_agent_modules(
    imm,
    agents_output,
    agents_input,
    data_context,
    brand_url,
    entity_url,
    color_mode="parent_contrast",
):
    """
    Run all agent modules for complete population.
    
    Args:
        imm: Input mapping object
        agents_output: Agents output object
        agents_input: Agents input object
        data_context: Data context for agents
        brand_url: Brand URL for data context
        entity_url: Entity URL for data context
        color_mode: Color mode for agents (default: "parent_contrast")
    """
    logger.info("🤖 Using AGENT-BASED population (automatic)")
    
    # Run color agent modules
    logger.info(f"🎨 Running color agent modules (mode: {color_mode})...")
    container_color_agent_module(
        imm=imm, 
        agents_output=agents_output, 
        agents_input=agents_input
    )
    text_color_agent_module(
        imm=imm, 
        agents_output=agents_output, 
        agents_input=agents_input, 
        mode=color_mode
    )
    button_color_agent_module(
        imm=imm, 
        agents_output=agents_output, 
        agents_input=agents_input, 
        mode=color_mode
    )
    misc_color_agent_module(
        imm=imm, 
        agents_output=agents_output, 
        agents_input=agents_input, 
        mode=color_mode
    )
    input_color_agent_module(
        imm=imm,
        agents_output=agents_output,
        agents_input=agents_input,
        mode=color_mode
    )
    
    # Run content agent modules
    logger.info("📝 Running content agent modules...")
    semantic_name_agent_module(
        imm=imm, 
        agents_output=agents_output, 
        agents_input=agents_input
    )
    variation_config = build_variation_config()
    content_text_agent_module(
        imm=imm, 
        agents_output=agents_output, 
        agents_input=agents_input,
        variation_config=variation_config
    )
    content_html_agent_module(
        imm=imm,
        agents_output=agents_output,
        agents_input=agents_input,
    )
    content_image_agent_module(
        imm=imm,
        data_context=data_context,
        brand_url=brand_url,
        entity_url=entity_url,
        agents_output=agents_output,
        agents_input=agents_input,
        variation_config=variation_config
    )
    content_video_agent_module(
        imm=imm,
        data_context=data_context,
        brand_url=brand_url,
        entity_url=entity_url,
        agents_output=agents_output,
        agents_input=agents_input,
        variation_config=variation_config
    )
    content_product_agent_module(
        imm=imm,
        data_context=data_context,
        agents_output=agents_output,
        agents_input=agents_input,
        variation_config=variation_config
    )
