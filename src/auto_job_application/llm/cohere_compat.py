from typing import Any, cast

from browser_use.llm import ChatOpenAI, compatible_profile
from openai import AsyncOpenAI
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

UNSUPPORTED_KEYS = {
    "allOf",
    "oneOf",
    "not",
    "minimum",
    "maximum",
    "exclusiveMinimum",
    "exclusiveMaximum",
    "min_items",
    "minItems",
    "max_items",
    "maxItems",
    "minLength",
    "maxLength",
}
UNSUPPORTED_REGEX_TOKENS = ("^", "$", "?=", "?!")
SUPPORTED_FORMATS = {"date-time", "uuid", "date", "time"}
SCHEMA_MAP_KEYS = {"properties", "patternProperties", "$defs", "definitions", "dependentSchemas"}


def _is_supported(key: str, value: Any) -> bool:
    if key in UNSUPPORTED_KEYS:
        return False
    if key == "pattern":
        return isinstance(value, str) and not any(token in value for token in UNSUPPORTED_REGEX_TOKENS)
    if key == "format":
        return value in SUPPORTED_FORMATS
    return True


def clean_schema(obj: Any) -> Any:
    if isinstance(obj, dict):
        cleaned = {}
        for key, value in obj.items():
            if not _is_supported(key, value):
                continue
            if key in SCHEMA_MAP_KEYS and isinstance(value, dict):
                cleaned[key] = {
                    schema_key: clean_schema(schema)
                    for schema_key, schema in value.items()
                    if key != "patternProperties" or _is_supported("pattern", schema_key)
                }
            else:
                cleaned[key] = clean_schema(value)
        return cleaned
    if isinstance(obj, list):
        return [clean_schema(item) for item in obj]
    return obj


class CohereCompatChatOpenAI(ChatOpenAI):
    """ChatOpenAI subclass that strips JSON Schema keywords unsupported by Cohere."""

    def pydantic_model(self) -> OpenAIChatModel:
        client = AsyncOpenAI(
            api_key=self.api_key or None,
            base_url=self.base_url,
        )
        original_create = client.chat.completions.create

        async def patched_create(*args: Any, **kwargs: Any) -> Any:
            response_format = kwargs.get("response_format")
            if isinstance(response_format, dict):
                kwargs["response_format"] = clean_schema(response_format)
            return await original_create(*args, **kwargs)

        client.chat.completions.create = patched_create  # type: ignore[method-assign]
        provider = OpenAIProvider(openai_client=client)
        return OpenAIChatModel(
            self.model,
            provider=provider,
            profile=cast("Any", compatible_profile()),
        )
