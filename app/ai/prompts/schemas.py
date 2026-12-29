from string import Template
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator
)


NonEmptyString = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1
    )
]


class PromptExample(BaseModel):

    model_config = ConfigDict(extra="forbid")

    input: NonEmptyString
    output: NonEmptyString


class PromptDefinition(BaseModel):

    model_config = ConfigDict(extra="forbid")

    name: str = Field(
        pattern=r"^[a-z][a-z0-9_]*$"
    )

    version: str = Field(
        pattern=r"^v[1-9][0-9]*$"
    )

    description: NonEmptyString

    instructions: NonEmptyString

    variables: list[str]

    user_input_template: NonEmptyString

    examples: list[PromptExample] = Field(
        default_factory=list
    )

    @model_validator(mode="after")
    def validate_placeholders(self):

        template = Template(self.user_input_template)

        if not template.is_valid():
            raise ValueError("Invalid template syntax")

        declared = set(self.variables)

        placeholders = set(template.get_identifiers())

        if len(declared) != len(self.variables):
            raise ValueError("Duplicate variables declared")

        if declared != placeholders:
            raise ValueError(
                f"Variable mismatch. "
                f"Declared: {sorted(declared)}, "
                f"Template: {sorted(placeholders)}"
            )

        return self


class RenderedPrompt(BaseModel):

    model_config = ConfigDict(extra="forbid")

    name: str
    version: str
    instructions: NonEmptyString
    user_input: NonEmptyString




PromptVersion = Annotated[
    str,
    StringConstraints(pattern=r"^v[1-9][0-9]*$")
]


class PromptRegistryEntry(BaseModel):

    model_config = ConfigDict(extra="forbid")

    active_version: PromptVersion

    versions: list[PromptVersion] = Field(
        min_length=1
    )

    @model_validator(mode="after")
    def validate_versions(self):

        if len(self.versions) != len(set(self.versions)):
            raise ValueError("Duplicate prompt versions")

        if self.active_version not in self.versions:
            raise ValueError(
                "Active version must be registered"
            )

        return self


class PromptRegistry(BaseModel):

    model_config = ConfigDict(extra="forbid")

    prompts: dict[str, PromptRegistryEntry] = Field(
        min_length=1
    )