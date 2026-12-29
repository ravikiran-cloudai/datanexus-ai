import re
from pathlib import Path
from string import Template

import yaml

from pydantic import ValidationError

from app.ai.prompts.schemas import (
    PromptDefinition,
    RenderedPrompt
)

from app.ai.prompts.registry import (
    resolve_prompt_version,
    PromptRegistryError
)


PROMPT_ROOT = Path(__file__).resolve().parent


class PromptLoadError(ValueError):
    pass


def load_prompt(
    name: str,
    version: str | None = None
) -> PromptDefinition:

    # Validate identifiers before accessing filesystem

    if not re.fullmatch(r"[a-z][a-z0-9_]*", name):
        raise PromptLoadError("Invalid prompt name")

    if version is not None:

        if not re.fullmatch(r"v[1-9][0-9]*", version):
            raise PromptLoadError("Invalid prompt version")

    try:

        version = resolve_prompt_version(name, version)

    except PromptRegistryError as exc:

        raise PromptLoadError(str(exc)) from exc

    root = PROMPT_ROOT.resolve()

    path = (
        root / name / f"{version}.yaml"
    ).resolve()

    # Prevent reading files outside prompts directory

    if not path.is_relative_to(root):
        raise PromptLoadError("Invalid prompt path")

    if not path.is_file():
        raise PromptLoadError(
            f"Prompt not found: {name}/{version}"
        )

    try:

        with path.open(encoding="utf-8") as file:
            raw_prompt = yaml.safe_load(file)

        prompt = PromptDefinition.model_validate(
            raw_prompt
        )

    except (OSError, yaml.YAMLError, ValidationError) as exc:

        raise PromptLoadError(
            f"Unable to load prompt: {name}/{version}"
        ) from exc

    # Verify metadata matches requested prompt

    if prompt.name != name or prompt.version != version:
        raise PromptLoadError(
            "Prompt metadata mismatch"
        )

    return prompt


def render_prompt(
    prompt: PromptDefinition,
    variables: dict[str, str]
) -> RenderedPrompt:

    required = set(prompt.variables)

    provided = set(variables)

    if required != provided:

        missing = required - provided
        unexpected = provided - required

        raise ValueError(
            f"Missing: {sorted(missing)}, "
            f"Unexpected: {sorted(unexpected)}"
        )

    if any(
        not isinstance(value, str)
        for value in variables.values()
    ):
        raise ValueError("Prompt variables must be strings")

    instructions = prompt.instructions

    # Process optional few-shot examples

    if prompt.examples:

        instructions += """

REFERENCE EXAMPLES:
These demonstrate expected behavior only.
Do not use their values as current business evidence.
"""

        for index, example in enumerate(
            prompt.examples,
            start=1
        ):

            instructions += f"""

                EXAMPLE {index}

                INPUT:
                {example.input}

                EXPECTED OUTPUT:
                {example.output}
                """

    user_input = Template(
        prompt.user_input_template
    ).substitute(variables)

    return RenderedPrompt(
        name=prompt.name,
        version=prompt.version,
        instructions=instructions,
        user_input=user_input
    )


