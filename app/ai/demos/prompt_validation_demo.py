from pathlib import Path

import yaml

from pydantic import ValidationError

from app.ai.prompts.schemas import PromptDefinition


PROMPT_DIR = (
    Path(__file__).resolve().parents[1]
    / "prompts"
    / "analytics"
)


def main():

    for version in ["v1", "v2"]:

        path = PROMPT_DIR / f"{version}.yaml"

        with path.open(encoding="utf-8") as file:
            raw_prompt = yaml.safe_load(file)

        try:

            prompt = PromptDefinition.model_validate(
                raw_prompt
            )

            print("VALIDATION: PASS")
            print("Prompt:", prompt.name)
            print("Version:", prompt.version)
            print("Variables:", prompt.variables)
            print("Examples:", len(prompt.examples))

        except ValidationError as exc:

            print("VALIDATION: FAIL")
            print(exc)

        print("-" * 60)


if __name__ == "__main__":
    main()