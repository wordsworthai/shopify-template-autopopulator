def _convert_to_int(value):
    # Remove commas
    # If the data is stored and formatted as number, the string read can look like 1,643.00
    #  we handle this condition.
    value_no_commas = value.replace(',', '')
    
    # Convert to float first to handle decimal points, then to int
    try:
        return int(float(value_no_commas))
    except ValueError:
        raise ValueError(f"Unable to convert '{value}' to an integer.")

def _convert_to_float(value):
    # Remove commas
    # If the data is stored and formatted as number, the string read can look like 1,643.00
    #  we handle this condition.
    value_no_commas = value.replace(',', '')
    
    # Convert to float first to handle decimal points, then to int
    try:
        return float(value_no_commas)
    except ValueError:
        raise ValueError(f"Unable to convert '{value}' to an float.")


def apply_dt(value, dtype):
    if dtype == "STRING":
        return value
    elif dtype == "NUMBER":
        return _convert_to_int(value)
    elif dtype == "FLOAT":
        return _convert_to_float(value)
    elif dtype.startswith("BOOL"):
        true_false_def = dtype.split("||")[1]
        true_false_def_parts = true_false_def.split(",")
        assert len(true_false_def_parts) == 2
        true_str = ""
        false_str = ""
        if true_false_def_parts[0].startswith("1:"):
            assert true_false_def_parts[1].startswith("0:")
            true_str = true_false_def_parts[0][2:]
            false_str = true_false_def_parts[1][2:]
        elif true_false_def_parts[0].startswith("0:"):
            assert true_false_def_parts[1].startswith("1:")
            true_str = true_false_def_parts[1][2:]
            false_str = true_false_def_parts[0][2:]
        else:
            assert False, "Invalid schema spec for BOOL"
        assert value in [true_str, false_str], (value, true_str, false_str)
        return value == true_str
    elif dtype.startswith("ENUM"):
        enum_spec = dtype.split("||")[1]
        enum_strings = enum_spec.split(",")
        enum_strings = [e.strip() for e in enum_strings]
        assert value in enum_strings, (value, enum_strings)
        return value
    elif dtype.startswith("LIST_STR"):
        if value == '' or value == ' ':
            return []
        sep = dtype.split("||")[1]
        parts = value.split(sep)
        parts = [p.strip() for p in parts]
        return parts
    elif dtype.startswith("LIST_FLOAT"):
        if value == '' or value == ' ':
            return []
        sep = dtype.split("||")[1]
        parts = value.split(sep)
        parts = [p.strip() for p in parts]
        parts = [float(p) for p in parts]
        return parts
    else:
        assert False, ("Unsupported data type.", dtype)


def apply_datatypes_to_csv_input(worksheet, datatypes_schema):
    output = []
    for item in worksheet:
        local_dict = {}
        for key, str_value in item.items():
            dtype = datatypes_schema[key]
            local_dict[key] = apply_dt(str_value, dtype)
        output.append(local_dict)
    return output
