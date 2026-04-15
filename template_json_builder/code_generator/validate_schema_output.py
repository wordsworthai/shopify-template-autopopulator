import re

def validate_section_output_data(section_output_data_mapping):
    failed_rows = []

    for section_name, section_output_data in section_output_data_mapping.items():
        section_schema = section_output_data.section_schema

        # Rule 1: section_settings should not exceed 250
        if len(section_schema.section_settings) > 250:
            failed_rows.append({
                "error_type": "SECTION_SETTINGS_GT_250",
                "error_message": f"Num settings found: {len(section_schema.section_settings)}",
                "error_meta": section_name
            })

        # Rule 2: header content should not exceed 50 characters in section_settings
        for element in section_schema.section_settings:
            if element.get('type') == 'header' and len(element.get('content', '')) > 50:
                failed_rows.append({
                    "error_type": "HEADER_CONTENT_LEN_GT_50",
                    "error_message": f"{element['content']} has length: {len(element['content'])}",
                    "error_meta": section_name
                })

        # Rule 3: block settings should not exceed 250 per block_type
        for block_type, block_settings in section_schema.block_type_to_block_section_settings.items():
            if len(block_settings) > 250:
                failed_rows.append({
                    "error_type": "BLOCK_SETTINGS_GT_250",
                    "error_message": f"Num settings found: {len(block_settings)}",
                    "error_meta": f"{section_name} / {block_type}"
                })

            # Rule 3.5: block_type should not exceed 25 characters
            if len(block_type) > 25:
                failed_rows.append({
                    "error_type": "BLOCK_TYPE_LEN_GT_25",
                    "error_message": f"Block type length greater than 25, found: {len(block_type)}",
                    "error_meta": f"{section_name} / {block_type}"
                })

            # Rule 4: header content should not exceed 50 characters in block settings
            for element in block_settings:
                if element.get('type') == 'header' and len(element.get('content', '')) > 50:
                    failed_rows.append({
                        "error_type": "BLOCK_HEADER_CONTENT_LEN_GT_50",
                        "error_message": f"{element['content']} has length: {len(element['content'])}",
                        "error_meta": f"{section_name} / {block_type}"
                    })

        # Rule 5: section filename should not exceed 50 characters
        if len(section_name) > 50:
            failed_rows.append({
                "error_type": "SECTION_FILENAME_LEN_GT_50",
                "error_message": "Section filename length greater than 50",
                "error_meta": section_name
            })
        
        # Rule 5b: section filename should only contain alphanumeric characters and underscores
        if not re.match(r'^[a-zA-Z0-9_]+$', section_name):
            failed_rows.append({
                "error_type": "SECTION_FILENAME_INVALID_CHARS",
                "error_message": "Section filename contains invalid characters. Only letters, numbers, and underscores are allowed.",
                "error_meta": section_name
            })

        # Rule 6: section name should not exceed 25 characters
        if len(section_output_data.section_name) > 25:
            failed_rows.append({
                "error_type": "SECTION_NAME_LEN_GT_25",
                "error_message": f"Section name length greater than 25, found: {len(section_output_data.section_name)}",
                "error_meta": f"{section_name} / {section_output_data.section_name}"
            })

        # Rule 7: Check for duplicate element_ids in section_settings
        element_ids = [element.get('id') for element in section_schema.section_settings if element.get('id')]
        if len(element_ids) != len(set(element_ids)):
            duplicates = [id for id in element_ids if element_ids.count(id) > 1]
            failed_rows.append({
                "error_type": "DUPLICATE_ELEMENT_ID",
                "error_message": f"Duplicate element IDs found: {set(duplicates)}",
                "error_meta": section_name
            })

        # Rule 8: Similar check for block_settings
        for block_type, block_settings in section_schema.block_type_to_block_section_settings.items():
            block_element_ids = [element.get('id') for element in block_settings if element.get('id')]
            if len(block_element_ids) != len(set(block_element_ids)):
                duplicates = [id for id in block_element_ids if block_element_ids.count(id) > 1]
                failed_rows.append({
                    "error_type": "DUPLICATE_BLOCK_ELEMENT_ID",
                    "error_message": f"Duplicate element IDs found: {set(duplicates)}",
                    "error_meta": f"{section_name} / {block_type}"
        })

    return failed_rows