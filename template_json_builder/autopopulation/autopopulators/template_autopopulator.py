"""
TemplateAutopopulator is the main orchestrator for the entire template generation process.
"""

from typing import List, Dict, Any
from template_json_builder.autopopulation.autopopulators.graph_state import AgentsTemplateContext
from template_json_builder.models.autopop_dataclasses.section_autopopulation import SectionTemplateJsonGeneration
from template_json_builder.autopopulation.autopopulators.section_autopopulator import SectionAutopopulator
from template_json_builder.autopopulation.autopopulators.template_generation_utils import create_template_json
from template_json_builder.models.autopop_dataclasses.pipeline_dataclasses import TemplateAgentsOutput, TemplateModuleLevelContext, TemplateContext
from template_json_builder.autopopulation.autopopulators.module_registry.module_registry import ModuleRegistry
from template_json_builder.autopopulation.autopopulators.module_registry.types import RegistryProfile
from template_json_builder.autopopulation.autopopulators.template_scope_populators import TemplateScopePopulator
from template_json_builder.autopopulation.autopopulators.graph_state import AutopopDataDependencies, AutopopCodeDependencies
from template_json_builder.models.schema_and_code.element_level_properties import AutopopulationModuleTypes
from template_json_builder.utils.section_metadata_providers.get_providers import get_providers_from_data_deps
import logging

logger = logging.getLogger(__name__)

class TemplateAutopopulator:
    """
    Main autopopulator that orchestrates the entire template generation process.
    """
    
    def __init__(
        self, 
        data_dependencies: AutopopDataDependencies, 
        code_dependencies: AutopopCodeDependencies, 
        registry_profile: RegistryProfile,
        agent_outputs: Dict[str, Any],
        enforce_data_exists: bool = True
    ):
        # The provider classes build on input data.
        # We pass data instead of classes so input and output of this step can be easily
        # serialized to be used as a node in lang graph.
        self.providers = get_providers_from_data_deps(data_dependencies)
        
        self.module_registry = ModuleRegistry(registry_profile)
        
        # The original code dependencies on which we run autopopulation
        self.code_dependencies = code_dependencies

        # Output from agents run in parallel, Different template / section level
        # populators consume this information and populate the respective element level 
        # properties. Not all agent output are populated at once. We incrementally populate 
        # in order and template json gets build slowly over iterations.
        self.agent_outputs = agent_outputs
        
        # Whether to enforce data exists (fail fast) or gracefully degrade
        self.enforce_data_exists = enforce_data_exists

        # The autoppulators for individual sections.
        self.section_autopopulators: Dict[str, SectionAutopopulator] = {}

        # Section order in which we run autopopulation. Also order of sections in template.
        self.section_order: List[str] = []
        
        # The autopopulated sections.
        self.autopopulated_sections: List[SectionTemplateJsonGeneration] = []

        # Add context and outputs storage
        self.template_context: TemplateContext = None
        self.template_agents_output: TemplateAgentsOutput = None
    

    def _build_agent_template_context_string(self, module_name: str) -> str:
        """
        Build template-level agent context for a specific module.
        """
        return f"Template-level context for module: {module_name}"
        

    def build_template_agents_context(
        self, 
    ) -> TemplateContext:
        """
        Build template-level context from all sections.
        """

        def _build_template_agent_module_context(
            module_name: str
        ) -> TemplateModuleLevelContext:
            """
            Build template-level context for a specific module.
            """
            # Build section module contexts
            section_module_contexts = []
            for section_id_or_name in self.section_order:
                section_autopopulator = self.section_autopopulators[section_id_or_name]
                if module_name == AutopopulationModuleTypes.SEMANTIC_NAME.value:
                    section_module_context = section_autopopulator.build_section_semantic_name_inference_context()
                else:
                    section_module_context = section_autopopulator.build_section_agent_module_context(
                        module_name
                    )
                
                assert section_module_context, "section_module_context cannot be undefined."
                section_module_contexts.append(section_module_context)

            return TemplateModuleLevelContext(
                sections=section_module_contexts,
                module_name=module_name,
                template_agent_context=self._build_agent_template_context_string(module_name)
            )

        template_modules = self.module_registry.get_template_modules()
        for module in template_modules:
            template_module_context = _build_template_agent_module_context(
                module.module.value
            )
            if self.template_context is None:
                self.template_context = TemplateContext(
                    template_module_level_context={}
                )
            self.template_context.template_module_level_context[module.module.value] = template_module_context
        return self.template_context


    def create_template_agents_output(
        self, 
    ) -> TemplateAgentsOutput:
        """
        Create template-level outputs from context and signals.
        Uses template-scope populators to create outputs.
        
        Args:
            template_context: Template context to create outputs from
            
        Returns:
            TemplateAgentsOutput with outputs from template-scope populators
        """
        template_scope_populator = TemplateScopePopulator(
            self.section_autopopulators, 
            self.providers,
            self.module_registry
        )
        template_agents_output = template_scope_populator.run_template_scope_populators(
            self.template_context,
            self.agent_outputs
        )
        return template_agents_output
        

    def autopopulate_all_sections(
        self
    ) -> List[SectionTemplateJsonGeneration]:
        """
        Autopopulate an entire template by processing all sections.
        
        Args:
            sections: List of sections to autopopulate
            
        Returns:
            List of autopopulated sections
        """

        # Section autopopulators are already initialized in process_and_generate
        autopopulated_sections = []
        for section_id_or_name in self.section_order:
            section_autopopulator = self.section_autopopulators[section_id_or_name]
            autopopulated_section = section_autopopulator.autopopulate_section()
            autopopulated_sections.append(autopopulated_section)
                
        return autopopulated_sections
    

    def create_template_json_from_sections(
        self, 
        sections: List[SectionTemplateJsonGeneration], 
        use_generated: bool = True,
        use_expanded_format: bool = False
    ) -> Dict[str, dict]:
        """
        Create complete template JSON from multiple sections.
        
        Args:
            sections: List of autopopulated sections to convert
            use_generated: Whether to use generated_settings (True) or existing_settings (False)
            use_expanded_format: Whether to use expanded format (True) or Shopify format (False)
            
        Returns:
            Complete template JSON with all sections
        """
        template_json = {}
        for section in sections:
            # Use the template generation utility function
            section_json = create_template_json(
                section, 
                use_generated, 
                use_expanded_format
            )
            section_id_to_use = section.id
            if section.id.startswith('template--'):
                section_id_to_use = section_id_to_use.split('template--')[1]
            template_json[section_id_to_use] = section_json
        
        self.template_json = template_json
        return template_json
    
    
    def propagate_template_agents_output(self):
        """
        Propagate template outputs to section autopopulators.
        """
        for module_name, module_level_agent_output in self.template_agents_output.module_section_keyed_output.items():
            for section_name, section_level_outputs in module_level_agent_output.items():
                section_autopopulator = self.section_autopopulators[section_name]
                section_autopopulator.propagate_template_agents_output_to_section_level_elements(
                    module_name, 
                    section_level_outputs
                )


    def process_and_generate(
        self, 
        use_generated: bool = True,
        use_expanded_format: bool = False
    ) -> Dict[str, Any]:
        """
        Main function: Process sections and generate template JSON.
        This is the primary entry point for the entire pipeline.
        
        Args:
            use_generated: Whether to use generated or existing settings
            use_expanded_format: Whether to use expanded format (True) or Shopify format (False)
            
        Returns:
            Dictionary containing:
            - autopopulated_sections: List of processed sections
            - template_json: Complete template JSON
            - metadata: Processing information
        """
        logger.info(f"🚀 Starting template autopopulation process...")
        logger.info(f"📁 Processing {len(self.code_dependencies.parsed_sections)} sections")

        # Initialize sections and their autopopulators
        self._initialize_sections_and_autopopulators()

        # Build template context for template level modules.
        self.template_context = self.build_template_agents_context()

        # Populate the template json value from template level modules.
        # We store it in template_agents_output and propagate it to elements level next.
        self.template_agents_output = self.create_template_agents_output()
        
        # Pass template outputs to element level autopopulators
        self.propagate_template_agents_output()

        # Autopopulate all sections
        logger.info(f"🔄 Autopopulating sections...")
        self.autopopulated_sections = self.autopopulate_all_sections()

        # Generate template JSON
        logger.info(f"📝 Generating template JSON...")
        template_json = self.create_template_json_from_sections(
            self.autopopulated_sections, 
            use_generated, 
            use_expanded_format
        )

        # Collect font face declarations from all unique brand palettes
        font_face_declarations = self._get_all_font_face_declarations()
        
        return {
            "template_json": template_json,
            "custom_css": font_face_declarations,
            "sections_processed": len(self.code_dependencies.parsed_sections),
            "sections_autopopulated": len(self.autopopulated_sections),
        }        

    def _get_all_font_face_declarations(self):
        """
        Collect font face declarations from all unique brand palettes.
        This includes both template-level and section-level brand palettes.
        
        Returns:
            Concatenated font face declarations from all unique brand URLs
        """        
        # Collect brand URLs from template-level brand palette
        template_brand_provider = self.providers.get("brand_palette", None)
        if not template_brand_provider:
            raise ValueError("Brand palette provider not found")
        
        # Get font declarations for template-level brand palette
        font_declarations = template_brand_provider.get_font_face_declarations()
        return font_declarations

    def _initialize_sections_and_autopopulators(self):
        """
        Initialize sections data and section autopopulators.
        Also initialize element autopopulators, split their module settings and 
        process their module settings.
        
        Args:
            sections: List of sections to initialize
        """
        # Initialize sections data and section autopopulators
        self.section_autopopulators = {}
        
        for index, section in enumerate(self.code_dependencies.parsed_sections):
            # Add to order
            assert section.id not in self.section_order, (f"Section {section.id} with name: {section.section_name if section.section_name else 'unknown'} already in order", self.section_order)
            self.section_order.append(section.id)

            # Create section autopopulator
            section_autopopulator = SectionAutopopulator(
                section, 
                section_index = index,
                section_id = section.id, 
                providers= self.providers, 
                module_registry= self.module_registry,
                agent_outputs= self.agent_outputs,
                enforce_data_exists= self.enforce_data_exists
            )
            self.section_autopopulators[section.id] = section_autopopulator
            
            # Initialize element autopopulators and split their module settings
            # Also perform any post processing on module settings, before autopopulation starts
            # We also create the context for section level autopopulation.
            section_autopopulator.init_element_autopopulators_and_section_module_context()


    def build_agents_context(self) -> AgentsTemplateContext:
        """
        Build agents context for the template and all sections, used by other agents.
        """
        # Initialize sections and their autopopulators before building context.
        self._initialize_sections_and_autopopulators()

        # Build template context first
        template_context = self.build_template_agents_context()
        
        # Build section contexts and create section nodes
        sections = {}
        for section_id_or_name in self.section_order:
            section_autopopulator = self.section_autopopulators[section_id_or_name]
            
            # Build section context
            section_context = section_autopopulator.build_section_agents_context()
                        
            sections[section_id_or_name] = section_context
        
        # Create GraphState with all contexts
        agents_template_context = AgentsTemplateContext(
            template_context=template_context,
            sections=sections
        )
        
        return agents_template_context
