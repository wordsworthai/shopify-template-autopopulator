"""
Centralized logging configuration for template_json_builder package.

This module provides a way to configure logging across the entire package,
with options to suppress warnings and debug messages.

Usage:
    # Suppress all warnings and debug (default)
    from template_json_builder.logging_config import configure_logging
    configure_logging()
    
    # Or use environment variables:
    # TEMPLATE_JSON_BUILDER_SUPPRESS_WARNINGS=false
    # TEMPLATE_JSON_BUILDER_SUPPRESS_DEBUG=false
    
    # Or disable programmatically:
    configure_logging(suppress_warnings=False, suppress_debug=False)
"""
import logging
import os
from typing import Optional

# Default configuration
_DEFAULT_LOG_LEVEL = logging.ERROR  # Only show errors by default
_SUPPRESS_WARNINGS = True  # Suppress warnings by default
_SUPPRESS_DEBUG = True  # Suppress debug by default
_SUPPRESS_ALL = False  # Don't suppress all logs by default

# Environment variable names
ENV_LOG_LEVEL = "TEMPLATE_JSON_BUILDER_LOG_LEVEL"
ENV_SUPPRESS_WARNINGS = "TEMPLATE_JSON_BUILDER_SUPPRESS_WARNINGS"
ENV_SUPPRESS_DEBUG = "TEMPLATE_JSON_BUILDER_SUPPRESS_DEBUG"
ENV_SUPPRESS_ALL = "TEMPLATE_JSON_BUILDER_SUPPRESS_ALL"


def configure_logging(
    log_level: Optional[int] = None,
    suppress_warnings: Optional[bool] = None,
    suppress_debug: Optional[bool] = None,
    suppress_all: Optional[bool] = None,
    package_name: str = "template_json_builder"
) -> None:
    """
    Configure logging for the template_json_builder package.
    
    Args:
        log_level: Logging level (logging.ERROR, logging.WARNING, logging.INFO, logging.DEBUG).
                  If None, uses environment variable or default (ERROR).
        suppress_warnings: If True, suppresses all warning messages. If None, uses environment variable or default (True).
        suppress_debug: If True, suppresses all debug messages. If None, uses environment variable or default (True).
        suppress_all: If True, suppresses ALL log messages (including errors). If None, uses environment variable or default (False).
        package_name: Name of the package to configure (default: "template_json_builder").
    
    Environment Variables:
        TEMPLATE_JSON_BUILDER_LOG_LEVEL: Set to "ERROR", "WARNING", "INFO", or "DEBUG"
        TEMPLATE_JSON_BUILDER_SUPPRESS_WARNINGS: Set to "false" to enable warnings (default: "true")
        TEMPLATE_JSON_BUILDER_SUPPRESS_DEBUG: Set to "false" to enable debug (default: "true")
        TEMPLATE_JSON_BUILDER_SUPPRESS_ALL: Set to "true" to suppress ALL logs (default: "false")
    
    Examples:
        # Suppress all warnings and debug (default behavior)
        configure_logging()
        
        # Suppress ALL logs (including errors)
        configure_logging(suppress_all=True)
        
        # Enable warnings but suppress debug
        configure_logging(suppress_warnings=False)
        
        # Enable all logs
        configure_logging(suppress_warnings=False, suppress_debug=False, log_level=logging.DEBUG)
    """
    global _SUPPRESS_WARNINGS, _SUPPRESS_DEBUG, _SUPPRESS_ALL
    
    # Read from environment if not provided
    if log_level is None:
        env_log_level = os.getenv(ENV_LOG_LEVEL, "").upper()
        if env_log_level == "DEBUG":
            log_level = logging.DEBUG
        elif env_log_level == "INFO":
            log_level = logging.INFO
        elif env_log_level == "WARNING":
            log_level = logging.WARNING
        elif env_log_level == "ERROR":
            log_level = logging.ERROR
        else:
            log_level = _DEFAULT_LOG_LEVEL
    
    if suppress_warnings is None:
        env_suppress = os.getenv(ENV_SUPPRESS_WARNINGS, "true").lower()
        suppress_warnings = env_suppress in ("true", "1", "yes")
    
    if suppress_debug is None:
        env_suppress = os.getenv(ENV_SUPPRESS_DEBUG, "true").lower()
        suppress_debug = env_suppress in ("true", "1", "yes")
    
    if suppress_all is None:
        env_suppress = os.getenv(ENV_SUPPRESS_ALL, "false").lower()
        suppress_all = env_suppress in ("true", "1", "yes")
    
    _SUPPRESS_WARNINGS = suppress_warnings
    _SUPPRESS_DEBUG = suppress_debug
    _SUPPRESS_ALL = suppress_all
    
    # Get the root logger for the package
    root_logger = logging.getLogger(package_name)
    
    # If suppressing all logs, set level to CRITICAL + 1 (effectively disables all logs)
    if suppress_all:
        effective_level = logging.CRITICAL + 1
    else:
        # Determine effective level based on suppression flags
        # If suppressing warnings, we need at least ERROR level
        # If suppressing debug, we need at least INFO level
        effective_level = log_level
        if suppress_warnings:
            effective_level = max(effective_level, logging.ERROR)
        if suppress_debug:
            effective_level = max(effective_level, logging.INFO)
    
    # Set level on root logger
    root_logger.setLevel(effective_level)
    
    # Create a custom filter to suppress specific levels even if logger level allows them
    class SuppressionFilter(logging.Filter):
        def __init__(self, suppress_warnings: bool, suppress_debug: bool, suppress_all: bool):
            super().__init__()
            self.suppress_warnings = suppress_warnings
            self.suppress_debug = suppress_debug
            self.suppress_all = suppress_all
        
        def filter(self, record):
            # If suppressing all, block everything
            if self.suppress_all:
                return False
            if self.suppress_warnings and record.levelno == logging.WARNING:
                return False
            if self.suppress_debug and record.levelno == logging.DEBUG:
                return False
            return True
    
    # Apply filter to root logger
    suppression_filter = SuppressionFilter(suppress_warnings, suppress_debug, suppress_all)
    root_logger.addFilter(suppression_filter)
    
    # Also apply to all child loggers recursively
    # We'll configure common sub-packages explicitly
    child_packages = [
        f"{package_name}.utils",
        f"{package_name}.builders",
        f"{package_name}.models",
        f"{package_name}.db",
        f"{package_name}.ipsum_lorem_agents",
        f"{package_name}.autopopulation",
    ]
    
    for child_package in child_packages:
        child_logger = logging.getLogger(child_package)
        child_logger.setLevel(effective_level)
        # Remove any existing suppression filters and add new one
        child_logger.filters = [f for f in child_logger.filters if not isinstance(f, SuppressionFilter)]
        child_logger.addFilter(SuppressionFilter(suppress_warnings, suppress_debug, suppress_all))


def disable_warnings(package_name: str = "template_json_builder") -> None:
    """Convenience function to disable all warnings."""
    configure_logging(suppress_warnings=True, package_name=package_name)


def disable_debug(package_name: str = "template_json_builder") -> None:
    """Convenience function to disable all debug messages."""
    configure_logging(suppress_debug=True, package_name=package_name)


def enable_all_logs(package_name: str = "template_json_builder") -> None:
    """Convenience function to enable all log levels."""
    configure_logging(
        log_level=logging.DEBUG,
        suppress_warnings=False,
        suppress_debug=False,
        suppress_all=False,
        package_name=package_name
    )


def suppress_all_logs(package_name: str = "template_json_builder") -> None:
    """Convenience function to suppress ALL log messages (including errors)."""
    configure_logging(suppress_all=True, package_name=package_name)

