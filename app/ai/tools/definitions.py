from pydantic import BaseModel


def build_tool_definition(
    name: str,
    description: str,
    args_schema: type[BaseModel]
) -> dict:

    parameters = args_schema.model_json_schema()

    properties = parameters.get("properties", {})

    required = parameters.get("required", [])

    if parameters.get("additionalProperties") is not False:
        raise ValueError(
            "Tool schema must forbid additional properties"
        )

    if set(properties) != set(required):
        raise ValueError(
            "All tool arguments must be required"
        )

    return {
        "type": "function",
        "name": name,
        "description": description,
        "parameters": parameters,
        "strict": True
    }