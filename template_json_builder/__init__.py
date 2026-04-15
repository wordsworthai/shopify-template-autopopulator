"""
Template JSON Builder - Build template JSON from production sections.
"""
# Configure logging on package import
from template_json_builder.logging_config import configure_logging

# Auto-configure logging to suppress warnings and debug by default
# Can be overridden via environment variables or by calling configure_logging() directly
configure_logging()