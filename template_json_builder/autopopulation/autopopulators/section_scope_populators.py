"""
Section-scope populators for the autopopulation pipeline.
Handles section-level processing of modules like ELEMENT_COLOR and ELEMENT_BORDER_COLOR.
"""
import logging
from typing import Dict, Any
from template_json_builder.models.autopop_dataclasses.pipeline_dataclasses import SectionAgentsOutput, SectionContext
from template_json_builder.autopopulation.autopopulators.module_registry.module_registry import ModuleRegistry

logger = logging.getLogger(__name__)

class SectionScopePopulator:
    """
    Handles section-scope module processing.
    Manages the flow of settings from elements up to section level and back down.
    """
    
    def __init__(
        self, 
        element_autopopulators: Dict[str, Any], 
        providers: Dict[str, Any],
        module_registry: ModuleRegistry = None
    ):
        """
        Initialize section scope populator.
        
        Args:
            element_autopopulators: Dictionary of element autopopulators for accessing element settings
            providers: Providers
        """
        self.element_autopopulators = element_autopopulators
        self.providers = providers
        self.module_registry = module_registry

    def run_section_scope_populators(
        self, 
        section_context: SectionContext,
        agents_output: Dict[str, Any]
    ) -> SectionAgentsOutput:
        """
        Run section-scope populators to create section outputs.
        Phase 5: Execute section-level modules (ELEMENT_COLOR, ELEMENT_BORDER_COLOR) and create outputs.
        
        Args:
            section_context: Section context for populators
            agents_output: Output from agents run in parallel

        Returns:
            SectionAgentsOutput with decisions from section-scope populators
        """
        # logger.info(f"  🎯 Running section-scope populators...")
        
        # Create initial section outputs
        section_agents_output = SectionAgentsOutput(
            module_level_agent_output={},
        )

        # # Get section-scope modules from registry
        section_modules = self.module_registry.get_section_modules()
        # Run each section-scope module
        for module_entry in section_modules:
            module_name = module_entry.module.value
            # logger.info(f"    🔧 Running {module_name} (section scope)")

            # Get the module context for this specific module
            module_context = section_context.section_module_level_context[module_name]

            # Create populator instance
            populator = module_entry.populator_cls(module_name)

            # Process the module using the section level populator
            module_element_outputs = populator.populate_section_module_settings(
                module_context,
                self.providers,
                agents_output
            )
            
            # Add to module level outputs
            section_agents_output.module_level_agent_output[module_name] = module_element_outputs
            
        # logger.info(f"    ✅ Section-scope populators completed")
        return section_agents_output