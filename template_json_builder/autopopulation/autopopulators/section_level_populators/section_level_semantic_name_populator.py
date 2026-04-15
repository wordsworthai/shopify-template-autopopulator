from template_json_builder.models.autopop_dataclasses.pipeline_dataclasses import SectionModuleLevelContext, ElementModuleLevelOutput
from template_json_builder.autopopulation.autopopulators.copy_utils import deep_copy_settings
from typing import Dict, Any, Tuple, List, Optional
from template_json_builder.autopopulation.autopopulators.section_level_populators.section_level_populator import SectionLevelPopulator
from template_json_builder.autopopulation.autopopulators.element_level_populators.utils.styling_utils import infer_semantic_name

class DefaultSectionLevelSemanticNamePopulator(SectionLevelPopulator):
    """
    Default section-level populator that populates settings for semantic name inference.
    """
    
    def __init__(self, module_name: str):
        super().__init__(module_name)

    
    def populate_section_module_settings(
        self, 
        section_context: SectionModuleLevelContext,
        providers: Dict[str, Any] = {},
        agents_output: Dict[str, Any] = {}
    ) -> List[ElementModuleLevelOutput]:
        """
        Populate section module settings for semantic name inference.
        
        Args:
            section_context: The section context containing element module contexts
            agents_output: Agents output
            providers: Providers
        Returns:
            SectionAgentsOutput with semantic name inference settings
        """ 
        module_element_outputs = []
        for element_context in section_context.element_module_level_context:
            semantic_name = infer_semantic_name(element_context.element_id, element_context.element_type)

            module_element_outputs.append(
                ElementModuleLevelOutput(
                    element_id=element_context.element_id,
                    block_type=element_context.block_type,
                    element_type=element_context.element_type,
                    module_name=self.module_name,
                    module_settings=None,
                    metadata={'semantic_name': semantic_name}
                )
            )

        return module_element_outputs