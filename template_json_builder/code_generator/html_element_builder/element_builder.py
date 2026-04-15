import importlib
from template_json_builder.models.schema_and_code import element_level_properties

_BUILDER_MAPPING = {
    element_level_properties.ElementType.BUTTON: "template_json_builder.code_generator.html_element_builder.builders.button_builder",
    element_level_properties.ElementType.CONTAINER: "template_json_builder.code_generator.html_element_builder.builders.container_builder",
    element_level_properties.ElementType.TAG_CONTAINER: "template_json_builder.code_generator.html_element_builder.builders.container_builder",
    element_level_properties.ElementType.OUTER_CONTAINER: "template_json_builder.code_generator.html_element_builder.builders.outer_container_builder",
    element_level_properties.ElementType.ICON: "template_json_builder.code_generator.html_element_builder.builders.icon_builder",
    element_level_properties.ElementType.IMAGE: "template_json_builder.code_generator.html_element_builder.builders.image_builder",
    element_level_properties.ElementType.LINK: "template_json_builder.code_generator.html_element_builder.builders.link_builder",
    element_level_properties.ElementType.PRODUCT: "template_json_builder.code_generator.html_element_builder.builders.default_builder",
    element_level_properties.ElementType.TEXT: "template_json_builder.code_generator.html_element_builder.builders.text_builder",
    element_level_properties.ElementType.VIDEO: "template_json_builder.code_generator.html_element_builder.builders.video_builder",
    element_level_properties.ElementType.STAR: "template_json_builder.code_generator.html_element_builder.builders.star_builder",
    element_level_properties.ElementType.SIMPLE_VIDEO_AUTOPLAY_MUTE: "template_json_builder.code_generator.html_element_builder.builders.video_builder",
    element_level_properties.ElementType.INPUT: "template_json_builder.code_generator.html_element_builder.builders.input_builder",
    element_level_properties.ElementType.CHECKBOX: "template_json_builder.code_generator.html_element_builder.builders.checkbox_builder",
    element_level_properties.ElementType.DROPDOWN: "template_json_builder.code_generator.html_element_builder.builders.dropdown_builder",
    element_level_properties.ElementType.HTML: "template_json_builder.code_generator.html_element_builder.builders.html_builder",
    element_level_properties.ElementType.FORM: "template_json_builder.code_generator.html_element_builder.builders.form_builder",
}


def create_element(
    element_code_generation_config, 
    class_names, 
    use_database: bool = True,
    asset_mapper=None
):
    """
    Calls the create_element function from the appropriate builder module based on the element type.

    Parameters:
        element_code_generation_config (ElementType): The type of the element (e.g., ICON, BUTTON).
        class_names (list): List of CSS class names to apply.
        use_database (bool): Unused, kept for API compatibility.
        asset_mapper: Unused, always None. Builders use file system fallback.

    Returns:
        str: The generated HTML code for the specified element type.

    Raises:
        ValueError: If the element type is not valid or the corresponding builder module/function is not found.
    """
    element_type = element_level_properties.ElementType(element_code_generation_config.element_info.element_type)
    if not isinstance(element_type, element_level_properties.ElementType):
        raise ValueError("Invalid element type. Must be an instance of ElementType.")

    # Explicit mapping of element types to builder modules

    module_name = _BUILDER_MAPPING.get(element_type)
    if not module_name:
        raise ValueError(f"No builder module mapped for element type '{element_type}'.")

    try:
        builder_module = importlib.import_module(module_name)
    except ImportError:
        raise ValueError(f"Builder module '{module_name}' not found.")

    # Ensure the create_element function exists in the module
    if not hasattr(builder_module, "create_element"):
        raise ValueError(f"Module '{module_name}' does not have a 'create_element' function.")

    # asset_mapper is always None - builders use file system fallback
    asset_mapper = None

    # Call the create_element function and return the result
    create_element_func = getattr(builder_module, "create_element")
    element_output_code_obj = create_element_func(
        element_code_generation_config, 
        class_names, 
        asset_mapper
    )
    element_output_code_obj.element_type = element_type.value
    return element_output_code_obj


def reload_builder_modules():
    """
    Reloads all modules specified in the builder mapping.

    Parameters:

    Returns:
        dict: A mapping of element types to their reloaded module objects.
    """
    reloaded_modules = {}

    for element_type, module_path in _BUILDER_MAPPING.items():
        try:
            # Import the module
            module = importlib.import_module(module_path)
            # Reload the module
            reloaded_module = importlib.reload(module)
            # Store the reloaded module in the result dictionary
            reloaded_modules[element_type] = reloaded_module
        except ModuleNotFoundError as e:
            print(f"Error: Module '{module_path}' not found. {e}")
        except Exception as e:
            print(f"Error: Failed to reload module '{module_path}'. {e}")

    return reloaded_modules
