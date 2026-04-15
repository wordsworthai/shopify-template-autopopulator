import gspread
from template_json_builder.lib.google_sheet_utils import data_validation
from template_json_builder.lib.constants.google_sheets import GOOGLE_CREDS_PATH


def validate_header_and_parse_sheet(value_list, sheet_name, worksheet_schema, contained = False):
    header = value_list[0]
    if len(value_list) == 1:
        return []
    values = value_list[1:]
    expected_header = worksheet_schema[sheet_name]
    if not contained:
        if sorted(list(set(header))) != sorted(list(set(expected_header))):
            print("Found Header keys:", len(list(set(header))), list(set(header)))
            print("Expected Header keys:", len(list(set(expected_header))), list(set(expected_header)))
            print("Diff header keys:", list(set(expected_header) - set(header)))
            print("Diff header keys:", list(set(header) - set(expected_header)))
            assert False
    else:
        header_received = sorted(list(set(header)))
        expected_header = sorted(list(set(expected_header)))
        for name in expected_header:
            assert name in header_received, ("Expected key:", name)

    response = []
    for v in values:
        local_dict = {}
        for key in expected_header:
            local_dict[key] = v[header.index(key)]
        response.append(local_dict)
    return response


def extract_worksheets(google_sheets_id, google_creds_path, worksheet_names, worksheet_schema):
    print("Trying to connect and fetch the sheet.")
    gc = gspread.service_account(filename=google_creds_path)
    sh = gc.open_by_key(google_sheets_id)
    print("Google sheet fetch success.")
    response = {}
    for wname in worksheet_names:
        worksheet = sh.worksheet(wname)
        response[wname] = validate_header_and_parse_sheet(
            worksheet.get_all_values(), wname, worksheet_schema)
    return response


def extract_worksheet_using_schema(sheet_id, schema):
    """Extracts collections worksheet from a given sheet_id."""
    if not GOOGLE_CREDS_PATH:
        raise ValueError(
            "Set GOOGLE_APPLICATION_CREDENTIALS or GOOGLE_CREDS_PATH to a service account JSON file path."
        )
    worksheets = extract_worksheets(
        google_sheets_id=sheet_id, 
        google_creds_path=GOOGLE_CREDS_PATH, 
        worksheet_names=list(schema.keys()), 
        worksheet_schema={key: list(value.keys()) for key, value in schema.items()}
    )

    validated_worksheets = {}
    for worksheet_name, response in worksheets.items():
        validated_worksheets[worksheet_name] = data_validation.apply_datatypes_to_csv_input(response, schema[worksheet_name])
    return validated_worksheets
