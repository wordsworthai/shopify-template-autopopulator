"""
Template-scope populators for the autopopulation pipeline.
Handles template-level processing of modules like CONTAINER_COLOR.
"""

from typing import Dict, Any
from template_json_builder.models.autopop_dataclasses.pipeline_dataclasses import TemplateAgentsOutput, TemplateContext
from template_json_builder.autopopulation.autopopulators.module_registry.module_registry import ModuleRegistry    
import logging
logger = logging.getLogger(__name__)

class TemplateScopePopulator:
    """
    Handles template-scope module processing.
    Manages the flow of settings from sections up to template level and back down.
    """
    
    def __init__(
        self, 
        section_autopopulators: Dict[str, Any], 
        providers: Dict[str, Any],
        module_registry: ModuleRegistry = None
    ):
        """
        Initialize template scope populator.
        
        Args:
            section_autopopulators: Dictionary of section autopopulators for accessing element settings
            providers: Providers
        """
        self.section_autopopulators = section_autopopulators
        self.providers = providers
        self.module_registry = module_registry

    def run_template_scope_populators(
        self, 
        template_context: TemplateContext,
        agents_output: Dict[str, Any]
    ) -> TemplateAgentsOutput:
        """
        Run template-scope populators to create template outputs.
        Phase 5: Execute template-level modules (CONTAINER_COLOR) and create outputs.
        
        Args:
            template_context: Template context for populators
            agents_output: Output from agents run in parallel
        Returns:
            TemplateAgentsOutput with decisions from template-scope populators
        """
        # logger.info(f"🎯 Running template-scope populators...")
        
        # Get template-scope modules from registry
        template_modules = self.module_registry.get_template_modules()
        
        # Create initial template outputs
        template_agents_output = TemplateAgentsOutput(
            module_section_keyed_output={}
        )
        
        # Run each template-scope module
        for module_entry in template_modules:
            # logger.info(f"  🔧 Running {module_entry.module.value} (template scope)")
            
            module_name = module_entry.module.value

            # Get the module context for this specific module
            module_context = template_context.template_module_level_context[module_name]
            
            # Create populator instance for this module.
            populator = module_entry.populator_cls(module_name)

            # Process the module using the populator.
            section_keyed_outputs = populator.populate_template_module_settings(
                module_context,
                self.providers,
                agents_output
            )

            # Add to module name keyed outputs
            template_agents_output.module_section_keyed_output[module_name] = section_keyed_outputs
        
                
        # logger.info(f"  ✅ Template-scope populators completed")
        return template_agents_output