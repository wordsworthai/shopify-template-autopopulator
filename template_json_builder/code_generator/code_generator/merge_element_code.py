from typing import List, Optional, Dict, Tuple
from collections import defaultdict
from template_json_builder.models.schema_and_code import ElementLevelLiquidCode
from bs4 import BeautifulSoup
from template_json_builder.models.schema_and_code import section_schema_properties
from template_json_builder.models.schema_and_code.generation import element_creation

def extract_outer_container_element(
    elements: List[Tuple[section_schema_properties.SectionElementDef, element_creation.ElementCreationResult]]
) -> Optional[ElementLevelLiquidCode]:
    """
    Detects and removes the outer container element from the list.
    Enforces that at most one such element is present.

    Args:
        elements: List of ElementLevelLiquidCode objects (mutated in-place).

    Returns:
        The outer container element if it exists, else None.

    Raises:
        ValueError: If more than one outer_container is found.
    """
    outer_container_indices = [
        idx for idx, el in enumerate(elements) if el[1].html_code.element_type == "outer_container"
    ]

    if len(outer_container_indices) > 1:
        raise ValueError("Multiple outer_container elements found. Only one is allowed.")
    
    if outer_container_indices:
        idx = outer_container_indices[0]
        return elements.pop(idx)  # remove from list and return it

    return None


def split_by_block_type(
    elements: List[Tuple[section_schema_properties.SectionElementDef, element_creation.ElementCreationResult]]
) -> Tuple[List[Tuple[section_schema_properties.SectionElementDef, element_creation.ElementCreationResult]], Dict[str, List[Tuple[section_schema_properties.SectionElementDef, element_creation.ElementCreationResult]]]]:
    """
    Splits elements into non-block elements and block elements grouped by block type.

    Args:
        elements: List of Tuple[section_schema_properties.SectionElementDef, element_creation.ElementCreationResult] objects.

    Returns:
        A tuple containing:
        - List of non-block elements
        - Dict of block elements grouped by block_type
    """
    non_block_elements = []
    block_elements_by_type = defaultdict(list)

    for el in elements:
        if el[1].html_code.is_element_inside_block:
            if not el[1].html_code.block_type:
                raise ValueError("Block element missing block_type.")
            block_elements_by_type[el[1].html_code.block_type].append(el)
        else:
            non_block_elements.append(el)

    return non_block_elements, dict(block_elements_by_type)


def _assert_keys_match(dict1: dict, dict2: dict, all_elements: List = None):  # Repurposing this function to return error for control fields
    keys1 = set(dict1.keys())
    keys2 = set(dict2.keys())
    
    if keys1 != keys2:
        missing_in_dict1 = keys2 - keys1
        missing_in_dict2 = keys1 - keys2
        error_parts = ["Control field validation failed:"]
        if missing_in_dict1 and all_elements:
            error_parts.append("Elements reference undefined control fields:")
            for undefined_control_field in missing_in_dict1:
                referencing_elements = []
                for element in all_elements:
                    if (element[0].control_field_data and 
                        element[0].control_field_data.control_field_id == undefined_control_field):
                        referencing_elements.append(element[0].element_data.element_id)
                if referencing_elements:
                    error_parts.append(f"  • '{undefined_control_field}' referenced by element_ids: {referencing_elements}")
                else:
                    error_parts.append(f"  • '{undefined_control_field}' (no referencing elements found)")
        elif missing_in_dict1:
            error_parts.append(f"Elements reference undefined control fields: {list(missing_in_dict1)}")
        if missing_in_dict2:
            error_parts.append(f"Control fields defined but never used: {list(missing_in_dict2)}")
            
        raise ValueError("\n".join(error_parts))


def assert_lists_match_unordered(list1: list, list2: list, control_field_id: str):
    if sorted(list1) != sorted(list2):
        raise ValueError(f"Lists do not match (ignoring order).\nList1 / Control field options: {list1}\nList2 / Corresponding elements: {list2} for: {control_field_id}")


def collect_all_liquid_code_snippets(
    elements: List[Tuple[section_schema_properties.SectionElementDef, element_creation.ElementCreationResult]]
) -> str:
    """
    Collects and concatenates all non-empty liquid_code strings from a list of elements.

    Args:
        elements: A list of tuples where each contains SectionElementDef and ElementCreationResult.

    Returns:
        A single string representing all liquid_code blocks joined by newlines.
    """
    liquid_code_parts = []

    for el in elements:
        liquid_code = el[1].html_code.liquid_code.strip() if el[1].html_code and el[1].html_code.liquid_code else ""
        if liquid_code:
            liquid_code_parts.append(liquid_code)

    return "\n".join(liquid_code_parts)


def replace_placeholder_with_indented_block(template: str, placeholder: str, replacement: str) -> str:
    """
    Finds the line containing the placeholder in the template, computes its indentation,
    and inserts the replacement text while preserving indentation on multiline replacements.

    Args:
        template (str): The full template containing the placeholder.
        placeholder (str): The placeholder string to be replaced.
        replacement (str): The multiline string to insert.

    Returns:
        str: The updated template with the properly indented replacement.
    
    Raises:
        ValueError: If the placeholder isn't found exactly once in the template.
    """
    lines = template.splitlines()
    
    # Find the placeholder line
    placeholder_lines = [line for line in lines if placeholder in line]
    if len(placeholder_lines) != 1:
        raise ValueError(f"Expected placeholder '{placeholder}' to appear exactly once in the template.")

    placeholder_line = placeholder_lines[0]
    indent_length = len(placeholder_line) - len(placeholder_line.lstrip())
    indent = " " * indent_length

    # Apply indentation to all but the first line of the replacement
    replacement_lines = replacement.strip().splitlines()
    if not replacement_lines:
        return template.replace(placeholder, "")

    formatted_replacement = [replacement_lines[0]] + [
        indent + line for line in replacement_lines[1:]
    ]
    adjusted_replacement = "\n".join(formatted_replacement)

    return template.replace(placeholder, adjusted_replacement)


def merge_liquid_code(
    elements: List[Tuple[section_schema_properties.SectionElementDef, element_creation.ElementCreationResult]]
) -> str:
    """
    Merges the liquid_code fields of all elements by simple newline-separated concatenation.

    Args:
        elements: List of ElementLevelLiquidCode objects.

    Returns:
        A single string with all liquid_code concatenated.
    """
    control_field_grouped_elements = {}
    control_field_ids = {}
    
    non_control_elements = []

    # print("Number of elements is:", len(elements))
    # for element in elements:
    #     print(element[0].element_data.element_id, element[0].element_data.is_element_inside_block, element[0].element_data.block_type)

    for element in elements:
        if (element[0].is_control_variable):
            control_field_ids[element[0].element_data.element_id] = element
        else:
            if element[0].control_field_data is None:
                non_control_elements.append(element)
            else:
                control_field_id=element[0].control_field_data.control_field_id
                control_field_value=element[0].control_field_data.control_field_value

                if control_field_id not in control_field_grouped_elements:
                    control_field_grouped_elements[control_field_id] = {}
                
                if control_field_value not in control_field_grouped_elements[control_field_id]:
                    control_field_grouped_elements[control_field_id][control_field_value] = []

                control_field_grouped_elements[control_field_id][control_field_value].append(element)
    
    # if control_field_ids and not control_field_grouped_elements:
    #     print("⚠️ Warning: grouped elements empty; skipping validation or using fallback.")
    # else:
    _assert_keys_match(control_field_ids, control_field_grouped_elements, elements)

    for control_field_id, control_field_element_def in control_field_ids.items():
        element_type = control_field_element_def[1].html_code.element_type
        assert element_type in ['control_checkbox', 'control_select']
        if element_type == 'control_checkbox':
            assert len(list(control_field_grouped_elements[control_field_id].keys())) == 1, (
                f"Expected exactly 1 key in control_field_grouped_elements[{control_field_id}], "
                f"but got {len(list(control_field_grouped_elements[control_field_id].keys()))} keys: "
                f"{list(control_field_grouped_elements[control_field_id].keys())}"
            )
            assert list(control_field_grouped_elements[control_field_id].keys())[0] == 'yes', (
                f"Expected first key in control_field_grouped_elements[{control_field_id}] to be 'yes', "
                f"but got '{list(control_field_grouped_elements[control_field_id].keys())[0]}'. "
                f"All keys: {list(control_field_grouped_elements[control_field_id].keys())}"
            )
        else:
            assert_lists_match_unordered(control_field_element_def[1].html_code.metadata['options'], list(control_field_grouped_elements[control_field_id].keys()), control_field_id)

    final_liquid_parts = []
    for control_field_id, control_field_element_def in control_field_ids.items():
        element_type = control_field_element_def[1].html_code.element_type
        control_field_liquid_code = control_field_element_def[1].html_code.liquid_code

        if element_type == 'control_checkbox':
            string_to_replace = "<!-- CHECKBOX_CONDITIONAL_ELEMENT_CODE -->"
            checkbox_liquid_code = collect_all_liquid_code_snippets(control_field_grouped_elements[control_field_id]['yes'])
            # if 'control_field_id' in control_field_grouped_elements:
            #     checkbox_liquid_code = collect_all_liquid_code_snippets(control_field_grouped_elements[control_field_id]['yes'])
            # else:
            #     checkbox_liquid_code = ''

            updated_liquid = replace_placeholder_with_indented_block(control_field_liquid_code, string_to_replace, checkbox_liquid_code)

            final_liquid_parts.append(updated_liquid)
        elif element_type == 'control_select':
            for option in control_field_element_def[1].html_code.metadata['options']:
                option_type_elements = control_field_grouped_elements[control_field_id][option]
                string_to_replace = f"<!-- SELECT_CONDITIONAL_ELEMENT_CODE_{option.upper()} -->"
                select_liquid_code = collect_all_liquid_code_snippets(option_type_elements)
                control_field_liquid_code = replace_placeholder_with_indented_block(control_field_liquid_code, string_to_replace, select_liquid_code)
            final_liquid_parts.append(control_field_liquid_code)
        else:
            assert False, "Unknown control element type"
    
    final_liquid_parts.append(collect_all_liquid_code_snippets(non_control_elements))
    return "\n".join(final_liquid_parts)


def merge_snippets_and_assets(
    elements: List[Tuple[section_schema_properties.SectionElementDef, element_creation.ElementCreationResult]]
) -> Tuple[Dict[str, str], Dict[str, str], Dict[str, str]]:
    """
    Merges all snippets, JS assets, and CSS assets from the list of elements.
    Ensures no conflicting definitions for the same key.

    Args:
        elements: List of ElementLevelLiquidCode objects.

    Returns:
        A tuple of merged dictionaries:
        - merged_snippets
        - merged_js_assets
        - merged_css_assets

    Raises:
        ValueError: If a key exists with different content in two elements.
    """
    merged_snippets: Dict[str, str] = {}
    merged_js_assets: Dict[str, str] = {}
    merged_css_assets: Dict[str, str] = {}

    for el in elements:
        html_code_obj = el[1].html_code
        # Snippets
        for key, value in html_code_obj.snippets.items():
            if key in merged_snippets and merged_snippets[key] != value:
                raise ValueError(f"Conflicting snippet definition for '{key}'")
            merged_snippets[key] = value

        # JS assets
        for key, value in html_code_obj.js_assets.items():
            if key in merged_js_assets and merged_js_assets[key] != value:
                raise ValueError(f"Conflicting JS asset definition for '{key}'")
            merged_js_assets[key] = value

        # CSS assets
        for key, value in html_code_obj.css_assets.items():
            if key in merged_css_assets and merged_css_assets[key] != value:
                raise ValueError(f"Conflicting CSS asset definition for '{key}'")
            merged_css_assets[key] = value

    return merged_snippets, merged_js_assets, merged_css_assets


def generate_block_level_liquid_code(
    block_type_level_liquid_code: Dict[str, str]
) -> str:
    """
    Generates the full Liquid loop and case structure for block rendering.

    Args:
        block_type_level_liquid_code: Dict mapping block types to their concatenated Liquid code.

    Returns:
        A Liquid string that loops over section.blocks and renders code by block type.
    """

    if not block_type_level_liquid_code:
        return ""

    case_blocks = []

    for block_type, code in block_type_level_liquid_code.items():
        block_lines = [
            "    {%- when '" + block_type + "' -%}",
            "      <div class=\"" + block_type + "-{{ block.id }}\" {{ block.shopify_attributes }}>",
            indent_liquid(code, 8),
            "      </div>"
        ]
        case_blocks.append("\n".join(block_lines))

    full_case_structure = "\n".join([
        "{%- for block in section.blocks -%}",
        "  {%- case block.type -%}",
        "\n".join(case_blocks),
        "  {%- endcase -%}",
        "{%- endfor -%}"
    ])

    return full_case_structure


def indent_liquid(code: str, spaces: int) -> str:
    """
    Indents each line of a Liquid code block by the given number of spaces.

    Args:
        code: The Liquid code string.
        spaces: Number of spaces to indent.

    Returns:
        Indented Liquid code as a string.
    """
    indent = " " * spaces
    return "\n".join(indent + line if line.strip() else "" for line in code.splitlines())


def merge_section_liquid_code(
    non_block_code: str,
    block_code: str
) -> str:
    """
    Concatenates the non-block and block-level Liquid code to produce final section Liquid HTML.

    Args:
        non_block_code: Merged Liquid code from non-block elements.
        block_code: Generated Liquid code for section.blocks.

    Returns:
        Final merged Liquid HTML code for the section.
    """
    parts = []

    if non_block_code.strip():
        parts.append(non_block_code.strip())

    if block_code.strip():
        parts.append(block_code.strip())

    return "\n\n".join(parts)


def find_innermost_div(tag):
    """
    Recursively finds the innermost <div> within a BeautifulSoup tag.
    """
    current = tag
    while True:
        child_divs = current.find_all("div", recursive=False)
        if not child_divs:
            return current
        current = child_divs[0]


def wrap_with_outer_container(
    final_liquid_code: str,
    outer_container: Optional[Tuple[section_schema_properties.SectionElementDef, element_creation.ElementCreationResult]]
) -> str:
    """
    Wraps the final section Liquid code with either the provided outer container,
    or a default section wrapper.

    Args:
        final_liquid_code: Merged HTML code (non-block + block).
        outer_container: An optional Tuple[section_schema_properties.SectionElementDef, element_creation.ElementCreationResult] representing the outer wrapper.

    Returns:
        Fully wrapped Liquid HTML code as a string.
    """
    if outer_container is None:
        # Fallback: basic wrapper
        return (
            '<div class="wwai-isolated-section">\n' +
            '<section class="section-{{ section.id }}">\n'
            f"{final_liquid_code.strip()}\n"
            '</section>'
            '\n</div>'
        )

    outer_container_html_code = outer_container[1].html_code
    assert outer_container_html_code.liquid_code, "Outer container liquid code must not be None"
    assert not outer_container_html_code.snippets, "Outer container liquid code should not use snippets"
    assert not outer_container_html_code.js_assets, "Outer container liquid code should not use js assets"
    assert not outer_container_html_code.is_element_inside_block

    # Step 1: Parse the outer container Liquid code
    soup = BeautifulSoup(outer_container_html_code.liquid_code, "html.parser")
    outer_div = soup.find("div")
    if not outer_div:
        raise ValueError("No <div> found in outer container")

    # Step 2: Find the innermost <div> and inject placeholder comment
    innermost_div = find_innermost_div(outer_div)
    placeholder_comment = "<!-- SECTION_CODE_PLACEHOLDER -->"
    innermost_div.append(BeautifulSoup(placeholder_comment, "html.parser"))

    # Step 3: Reconstruct outer container with placeholder
    placeholder_markup = soup.prettify()
    
    # Step 4: Replace placeholder with correctly indented final Liquid code
    final_wrapped_html = replace_placeholder_with_indented_block(
        template=placeholder_markup,
        placeholder=placeholder_comment,
        replacement=final_liquid_code.strip()
    )

    # Step 5: Wrap in outer <div class="section-{{ section.id }}">
    return (
        '<div class="wwai-isolated-section">\n' +
        '<section class="section-{{ section.id }}">\n' +
        final_wrapped_html.strip() +
        '\n</section>' +
        '\n</div>'
    )


def build_merged_section_liquid_code(
    all_element_def_and_output: List[Tuple[section_schema_properties.SectionElementDef, element_creation.ElementCreationResult]]
) -> ElementLevelLiquidCode:
    """
    Takes a list of element-level Liquid code objects and returns a final wrapped
    section-level ElementLevelLiquidCode after merging snippets, JS, and HTML.

    Args:
        all_element_def_and_output: Lisof Tuple[section_schema_properties.SectionElementDef, element_creation.ElementCreationResult] objects.

    Returns:
        A fully merged and wrapped ElementLevelLiquidCode for the section.
    """
    # Step 1: Merge snippets and JS assets
    merged_snippets, merged_js_assets, merged_css_assets = merge_snippets_and_assets(all_element_def_and_output)

    # Step 2: Extract (and remove) the outer container if present
    outer_container = extract_outer_container_element(all_element_def_and_output)

    # Step 3: Split into block vs non-block elements
    non_block_elements, block_elements = split_by_block_type(all_element_def_and_output)

    # Step 4: Merge non-block code
    non_block_elements_liquid_code = merge_liquid_code(non_block_elements)

    # Step 5: Merge block-type code
    block_type_level_liquid_code = {}
    for block_type, block_level_elements in block_elements.items():
        block_type_level_liquid_code[block_type] = merge_liquid_code(block_level_elements)
    block_liquid_code = generate_block_level_liquid_code(block_type_level_liquid_code)

    # Step 6: Combine both into a single string
    merged_code = merge_section_liquid_code(non_block_elements_liquid_code, block_liquid_code)

    # Step 7: Wrap with outer container (or fallback wrapper)
    wrapped_code = wrap_with_outer_container(
        merged_code,
        outer_container=outer_container
    )

    # Step 8: Create final ElementLevelLiquidCode
    return ElementLevelLiquidCode(
        liquid_code=wrapped_code,
        snippets=merged_snippets,
        js_assets=merged_js_assets,
        css_assets=merged_css_assets,
        is_element_inside_block=False,
        block_type=None,
        element_type="section"
    )