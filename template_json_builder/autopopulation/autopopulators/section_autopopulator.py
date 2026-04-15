"""
SectionAutopopulator handles autopopulation for entire sections.
"""

from typing import Dict, List, Any, Tuple
from template_json_builder.models.schema_and_code.element_level_properties import AutopopulationModuleTypes
from template_json_builder.models.autopop_dataclasses.section_autopopulation import (
    SectionTemplateJsonGeneration,
    ElementTemplateJsonGeneration
)
from template_json_builder.autopopulation.autopopulators.element_autopopulator import ElementAutopopulator
from template_json_builder.models.autopop_dataclasses.pipeline_dataclasses import SectionAgentsOutput, SectionModuleLevelContext, ElementModuleLevelOutput, SectionContext, SectionAgentContext
from template_json_builder.autopopulation.autopopulators.module_registry.module_registry import ModuleRegistry
from template_json_builder.autopopulation.autopopulators.section_scope_populators import SectionScopePopulator


class SectionAutopopulator:
    """
    Handles autopopulation for entire sections.
    """
    
    def __init__(
        self, 
        section: SectionTemplateJsonGeneration, 
        section_index: int,
        section_id: str,
        providers: Dict[str, Any],
        module_registry: ModuleRegistry,
        agent_outputs: Dict[str, Any],
        enforce_data_exists: bool = True
    ):
        # Store the original section supposed to be autopopulated.
        self.section = section
        self.section_index = section_index
        self.section_id = section_id

        # Providers to access data.
        self.providers = providers

        # Registry to get section modules.
        self.module_registry = module_registry

        # Output of all agents run upto this time when we create autopop json.
        # Its not necessary that all agents would be have till now.
        self.agent_outputs = agent_outputs
        
        # Whether to enforce data exists (fail fast) or gracefully degrade
        self.enforce_data_exists = enforce_data_exists

        # Keep track of all element autopopulators for multi-stage processing
        # Use (element_id, block_type) as key for uniqueness.
        self.element_autopopulators: Dict[Tuple[str, str], ElementAutopopulator] = {}
        self.autopopulated_elements: List[ElementTemplateJsonGeneration] = []
        
        # Add context and output storage
        self.section_context: SectionContext = None
        self.section_agents_output: SectionAgentsOutput = None


    def init_element_autopopulators_and_section_module_context(self):
        """
        Initialize the element autopopulators for the section.
        """
        for element in self.section.elements:
            element_key = self.get_element_key_for_section_element(element)
                        
            # Build element autopopulator.
            self.element_autopopulators[element_key] = ElementAutopopulator(
                element, 
                self.section_id,
                self.providers, 
                self.module_registry,
                self.enforce_data_exists
            )
            # Build module level settings
            self.element_autopopulators[element_key].build_module_settings()
        
        # Also perform any post processing on module settings, before autopopulation starts.
        self._process_module_settings()

        # Build section context. We use this for autopopulating element settings.
        self.build_section_agents_context()

    
    def _process_module_settings(self):
        """
        Process module settings for an element.
        """
        for element in self.section.elements:
            element_key = self.get_element_key_for_section_element(element)
            
            element_autopopulator = self.element_autopopulators[element_key]
            pass
            # element_autopopulator.process_module_settings(element)


    def _get_section_metadata_with_fallback(self) -> SectionAgentContext:
        """
        Retrieve section metadata with optional fallback based on enforce_data_exists.
        
        Returns:
            SectionAgentContext with metadata or default values if metadata unavailable
        """
        def _get_default_context() -> SectionAgentContext:
            """Return default context when metadata is unavailable."""
            return SectionAgentContext(
                section_index=self.section_index,
                section_l0="",
                section_l1="",
                section_style_description="",
                section_content_description="",
                section_content_providers=[],
                section_media_providers=[]
            )
        
        if self.enforce_data_exists:
            # Fail fast - let exceptions propagate
            layout_parents_info_metadata_provider = self.providers.get("layout_parents_info_metadata", None)
            if not layout_parents_info_metadata_provider:
                raise ValueError("Layout parents info metadata provider not found")
            section_id_lookup_key = layout_parents_info_metadata_provider.get_section_id_lookup_key(
                self.section_id
            )
            section_metadata_provider = self.providers.get("sections_metadata", None)
            if not section_metadata_provider:
                raise ValueError("Sections metadata provider not found")
            section_metadata = section_metadata_provider.get(section_id_lookup_key)
            return SectionAgentContext(
                section_index=self.section_index,
                section_l0=section_metadata.L0,
                section_l1=section_metadata.L1,
                section_style_description=section_metadata.section_description_styling,
                section_content_description=section_metadata.section_description_content,
                section_content_providers=section_metadata.required_providers_content,
                section_media_providers=section_metadata.required_providers_media
            )
        else:
            # Graceful degradation - return defaults on error
            try:
                layout_parents_info_metadata_provider = self.providers.get("layout_parents_info_metadata", None)
                if not layout_parents_info_metadata_provider:
                    raise ValueError("Layout parents info metadata provider not found")
                section_id_lookup_key = layout_parents_info_metadata_provider.get_section_id_lookup_key(
                    self.section_id
                )

                section_metadata_provider = self.providers.get("sections_metadata", None)
                if not section_metadata_provider:
                    raise ValueError("Sections metadata provider not found")
                section_metadata = section_metadata_provider.get(section_id_lookup_key)

                return SectionAgentContext(
                    section_index=self.section_index,
                    section_l0=section_metadata.L0,
                    section_l1=section_metadata.L1,
                    section_style_description=section_metadata.section_description_styling,
                    section_content_description=section_metadata.section_description_content,
                    section_content_providers=section_metadata.required_providers_content,
                    section_media_providers=section_metadata.required_providers_media
                )
            except Exception:
                return _get_default_context()

    def build_agent_section_context_string(self, section_name: str, module_name: str) -> str:
        """
        Build section-level agent context for a specific module.
        """
        return self._get_section_metadata_with_fallback()



    def build_section_agent_module_context(
        self, 
        module_name: str
    ) -> SectionModuleLevelContext:
        """
        Build section-level context for a specific module.
        We dont store anything at section level here, since it will also be called by 
        template level context builder.
        """
        # Build element module contexts
        element_module_contexts = []
        for element_key, element_autopopulator in self.element_autopopulators.items():
            element_module_context = element_autopopulator.build_element_module_context(
                module_name
            )
            if element_module_context:
                element_module_contexts.append(element_module_context)

        return SectionModuleLevelContext(
            section_id=self.section_id,
            section_name=self.section.section_name,
            module_name=module_name,
            element_module_level_context=element_module_contexts,
            section_agent_context=self.build_agent_section_context_string(
                self.section.section_name, 
                module_name
            )
        )
    
    
    def build_section_semantic_name_inference_context(self) -> SectionModuleLevelContext:
        """
        Build section-level context for semantic name inference.
        """
        element_module_contexts = []
        for _, element_autopopulator in self.element_autopopulators.items():
            element_module_context = element_autopopulator.build_element_semantic_name_inference_module_context()
            if element_module_context:
                element_module_contexts.append(element_module_context)

        return SectionModuleLevelContext(
            section_id=self.section.id,
            section_name=self.section.section_name,
            module_name=AutopopulationModuleTypes.SEMANTIC_NAME.value,
            element_module_level_context=element_module_contexts,
            section_agent_context=self.build_agent_section_context_string(
                self.section.section_name, 
                AutopopulationModuleTypes.SEMANTIC_NAME.value
            )
        )
    

    def build_section_agents_context(self) -> SectionContext:
        """
        Build section-level context from all modules, which run at section level.
        """
        # Only consider sections which will be autopopulated at section level.
        
        # Prepare context for modules.
        section_modules = self.module_registry.get_section_modules()
        for module in section_modules:
            if module.module.value in [AutopopulationModuleTypes.SEMANTIC_NAME.value]:
                self.section_context.section_module_level_context[module.module.value] = self.build_section_semantic_name_inference_context()
            else:
                section_module_context = self.build_section_agent_module_context(
                    module.module.value
                )
                if self.section_context is None:
                    self.section_context = SectionContext(
                        section_module_level_context={}
                    )
                self.section_context.section_module_level_context[module.module.value] = section_module_context
                
        return self.section_context
    
    
    def create_section_agents_output(self) -> SectionAgentsOutput:
        """
        Create section-level outputs from context, signals, and template outputs.
        
        Args:
            section_context: Section context to create outputs from
            section_signals: Collected signals from elements
            template_agents_output: Template-level outputs (for container color decisions)
            
        Returns:
            SectionAgentsOutput with decisions from section-scope populators
        """
        # Use section-scope populators to create outputs
        section_scope_populator = SectionScopePopulator(
            self.element_autopopulators, 
            self.providers,
            self.module_registry
        )
        section_agents_output = section_scope_populator.run_section_scope_populators(
            self.section_context,
            self.agent_outputs
        )
        return section_agents_output
    

    def propagate_section_agents_output(self):
        """
        Propagate section outputs to element autopopulators.
        """
        for module_name, module_level_agent_output in self.section_agents_output.module_level_agent_output.items():
            
            # The semantic name information is propagated separately.
            if module_name in [AutopopulationModuleTypes.SEMANTIC_NAME.value]:
                continue

            for element_level_output in module_level_agent_output:
                element_key = (
                    element_level_output.element_id, 
                    element_level_output.block_type
                )
                element_autopopulator = self.element_autopopulators[element_key]
                element_autopopulator.populate_module_settings(
                    module_name, 
                    element_level_output.module_settings
                )
    
    def propagate_template_agents_output_to_section_level_elements(
        self, 
        module_name: str,
        template_element_outputs: List[ElementModuleLevelOutput]
    ):
        """
        Propagate template outputs to element autopopulators.
        """
        
        for element_level_output in template_element_outputs:
            element_key = (
                element_level_output.element_id, 
                element_level_output.block_type
            )
            element_autopopulator = self.element_autopopulators[element_key]
            if module_name == AutopopulationModuleTypes.SEMANTIC_NAME.value:
                element_autopopulator.populate_element_semantic_metadata(
                    element_level_output.metadata
                )
            else:
                element_autopopulator.populate_module_settings(
                    module_name, 
                    element_level_output.module_settings
                )
    
    def propagate_section_agents_element_metadata(self):
        """
        Propagate element semantic metadata for an element.
        """
        if AutopopulationModuleTypes.SEMANTIC_NAME.value not in self.section_agents_output.module_level_agent_output:
            return
        
        for module_element_output in self.section_agents_output.module_level_agent_output[
            AutopopulationModuleTypes.SEMANTIC_NAME.value
        ]:
            element_key = (module_element_output.element_id, module_element_output.block_type)
            
            element_autopopulator = self.element_autopopulators[element_key]
            element_autopopulator.populate_element_semantic_metadata(
                module_element_output.metadata
            )


    def autopopulate_element_settings(self):
        """
        Autopopulate element settings for an element.
        """
        for element in self.section.elements:            
            element_autopopulator = self.element_autopopulators[self.get_element_key_for_section_element(element)]
            element_autopopulator.autopopulate_element_settings(element)


    def merge_module_settings(self):
        """
        Merge module settings for an element.
        """
        for element in self.section.elements:
            element_id = element.codegen.element_data.element_id
            block_type = element.codegen.element_data.block_type
            element_key = (element_id, block_type)
            
            element_autopopulator = self.element_autopopulators[element_key]
            element_autopopulator.merge_module_settings(element)


    def autopopulate_section(self) -> SectionTemplateJsonGeneration:
        """
        Autopopulate a section by processing all its elements.
        
        Args:
            section: The section to autopopulate
            
        Returns:
            Section with all elements autopopulated
        """
        # The element autopopulators are already initialized in init_element_autopopulators.
        # We use this for autopopulating element settings.
        # Create section outputs using section-scope populators and template outputs.
        self.section_agents_output = self.create_section_agents_output()

        # Create section-level output for semantic name inference.
        # This is used to propagate the semantic name inference output to element autopopulators.
        self.propagate_section_agents_element_metadata()

        self.propagate_section_agents_output()

        # Run all modules that autopopulate at element level.
        self.autopopulate_element_settings()

        # Merge module settings for an element. By this time section and template level
        # modules should have also propagated their settings to element level.
        self.merge_module_settings()
        
        # We are passing the same section elements as the input and output.
        # This is because we are not creating new elements, we are just updating the existing ones.
        return self.section
        

    def get_element_key_for_section_element(
        self, 
        element: ElementTemplateJsonGeneration
    ) -> Tuple[str, str]:
        """
        Get the key for an element.
        """
        element_id = element.codegen.element_data.element_id
        block_type = element.codegen.element_data.block_type
        return (element_id, block_type)