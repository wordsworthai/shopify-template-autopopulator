import csv

def group_dict_list_on_key(dict_list, keyfn):
    response = {}
    for item in dict_list:
        grouping_value = keyfn(item)
        if grouping_value not in response:
            response[grouping_value] = list()
        response[grouping_value].append(item)
    return response


def simplify_dict_list(dict_list, value_fn):
    response = []
    for item in dict_list:
        response.append(value_fn(item))
    if type(response[0]) == type('hello'):
        return list(set(response))
    else:
        return response


def simplify_group_table(grouped_table, group_value_fn):
    output = {}
    for key, value in grouped_table.items():
        output[key] = simplify_dict_list(value, group_value_fn)
    return output


def filter_on_key(dict_list, keyname, values_list):
    response = []
    for item in dict_list:
        if item[keyname] in values_list:
            response.append(item)
    return response


def validate_key_values(dict_list, keyname, values_list):
    for item in dict_list:
        assert item[keyname] in values_list, (item[keyname])


def delete_on_key(dict_list, keyname, values_list):
    response = []
    for item in dict_list:
        if item[keyname] in values_list:
            continue
        else:
            response.append(item)
    return response


def parse_csv(csv_file, delimiter=",", allow_empty=False):
    with open(csv_file, "r") as f:
        reader = csv.reader(f, delimiter=delimiter)
        headers = next(reader)
        output = []
        for row in reader:
            if allow_empty:
                if len(headers) > len(row):
                    row = row + [''] * (len(headers) - len(row))
            assert len(headers) == len(
                row), (len(headers), len(row), headers, row)
            dict_with_header_key = {
                key: value for key, value in zip(headers, row)}
            output.append(dict_with_header_key)
        return output


def remove_elements_with_filter_fn_true(dict_list, filter_fn):
    """We skip the row is filter_fn returns True"""
    output_rows = []
    for row in dict_list:
        response = filter_fn(row)
        assert response in [True, False]
        if not response:
            output_rows.append(row)
    return output_rows


def lookup_and_populate_column(
    dict_list, 
    lookup_key, 
    output_column_name, 
    lookup_map, 
    missing_default_value, 
    allow_missing = False
):
    """Lookup and populate columns in sheet."""
    if len(dict_list) == 0:
        return dict_list
    assert lookup_key in dict_list[0]
    assert output_column_name not in dict_list[0]
    response_dict_list = []
    for item in dict_list:
        item_cpy = dict(item)
        default_value = None
        if allow_missing:
            default_value = missing_default_value
        lookup_value = lookup_map.get(item[lookup_key], default_value)
        assert lookup_value is not None
        item_cpy[output_column_name] = lookup_value
        response_dict_list.append(item_cpy)
    return response_dict_list


def column_array_from_sheet(dict_list, key_name):
    """Get the column as an array from sheets."""
    return [item[key_name] for item in dict_list]


def insert_label_in_all_rows(rows, header, label_key, label_value):
    """Insert the given label key, value in all rows. This is used to populate labels per slice."""
    header_mod = list(header)
    header_mod.append(label_key)
    out_rows = []
    for row in rows:
        row_cpy = dict(row)
        row_cpy[label_key] = label_value
        out_rows.append(row_cpy)
    return out_rows, header_mod


def group_on_unique_key(dict_list, key_name):
    key_to_dict_list_mapping = group_dict_list_on_key(dict_list, keyfn=lambda item: item[key_name])
    output = {}
    for key, local_dict_list in key_to_dict_list_mapping.items():
        assert len(local_dict_list) == 1, key
        output[key] = local_dict_list[0]
    return output
