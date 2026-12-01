from auto_job_application.llm import clean_schema


def test_clean_schema_removes_unsupported_keys_recursively() -> None:
    schema = {
        "type": "object",
        "allOf": [{"type": "string"}],
        "oneOf": [{"type": "string"}],
        "not": {"type": "null"},
        "minimum": 1,
        "maximum": 10,
        "minLength": 1,
        "maxLength": 20,
        "properties": {
            "items": {
                "type": "array",
                "minItems": 1,
                "maxItems": 3,
                "items": {
                    "type": "string",
                    "pattern": "^(?=prefix)[a-z]+$",
                    "format": "email",
                    "min_items": 1,
                },
            }
        },
        "anyOf": [{"type": "string"}, {"type": "number"}],
        "examples": [{"maxItems": 2, "value": "kept"}],
    }

    assert clean_schema(schema) == {
        "type": "object",
        "properties": {
            "items": {
                "type": "array",
                "items": {"type": "string"},
            }
        },
        "anyOf": [{"type": "string"}, {"type": "number"}],
        "examples": [{"value": "kept"}],
    }


def test_clean_schema_preserves_supported_patterns_and_formats() -> None:
    schema = {
        "properties": {
            "date": {"type": "string", "format": "date"},
            "identifier": {"type": "string", "format": "uuid", "pattern": "[a-f0-9]+"},
            "timestamp": {"type": "string", "format": "date-time"},
            "time": {"type": "string", "format": "time"},
        }
    }

    assert clean_schema(schema) == schema


def test_clean_schema_preserves_property_names_that_match_schema_keywords() -> None:
    schema = {
        "type": "object",
        "properties": {
            "search_page": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string"},
                    "minimum": {"type": "number"},
                    "allOf": {"type": "boolean"},
                    "format": {"type": "string"},
                },
                "required": ["pattern", "minimum", "allOf", "format"],
            }
        },
        "required": ["search_page"],
    }

    assert clean_schema(schema) == schema


def test_clean_schema_preserves_scalar_values() -> None:
    assert clean_schema("schema") == "schema"
    assert clean_schema(3) == 3
