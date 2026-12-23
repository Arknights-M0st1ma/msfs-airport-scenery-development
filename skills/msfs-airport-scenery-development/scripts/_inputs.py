"""Shared validation for the offline tools."""
import json
import math


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'Duplicate JSON key: {key}')
        result[key] = value
    return result


def finite(text):
    value = float(text)
    if not math.isfinite(value):
        raise ValueError(f'Non-finite JSON number: {text}')
    return value


def read_json(path):
    """Keep BOM support for redirected output from Windows PowerShell."""
    try:
        return json.loads(path.read_bytes(), object_pairs_hook=unique_fields,
                          parse_constant=finite, parse_float=finite)
    except ValueError as error:
        raise ValueError(f'{path.name}: {error}') from error
