from pathlib import Path

import yaml

from pydantic import ValidationError

from app.ai.prompts.schemas import PromptRegistry


REGISTRY_FILE = (
    Path(__file__).resolve().parent
    / "registry.yaml"
)


class PromptRegistryError(ValueError):
    pass


def load_registry() -> PromptRegistry:

    try:

        with REGISTRY_FILE.open(encoding="utf-8") as file:
            raw_registry = yaml.safe_load(file)

        return PromptRegistry.model_validate(
            raw_registry
        )

    except (OSError, yaml.YAMLError, ValidationError) as exc:

        raise PromptRegistryError(
            "Unable to load prompt registry"
        ) from exc


def resolve_prompt_version(
    name: str,
    version: str | None = None
) -> str:

    registry = load_registry()

    entry = registry.prompts.get(name)

    if entry is None:
        raise PromptRegistryError(
            f"Prompt not registered: {name}"
        )

    selected_version = (
        entry.active_version
        if version is None
        else version
    )

    if selected_version not in entry.versions:
        raise PromptRegistryError(
            f"Unregistered version: {selected_version}"
        )

    return selected_version