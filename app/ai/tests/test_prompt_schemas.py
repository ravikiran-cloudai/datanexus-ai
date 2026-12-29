import unittest

from pydantic import ValidationError

from app.ai.prompts.schemas import PromptDefinition


class TestPromptSchemas(unittest.TestCase):

    def setUp(self):

        self.prompt = {
            "name": "analytics",
            "version": "v1",
            "description": "Analytics prompt",
            "instructions": "Use only verified data.",
            "variables": ["question"],
            "user_input_template": "${question}"
        }

        self.example = {
            "input": "What is GMV?",
            "output": "Gross Merchandise Value."
        }

    def test_zero_shot(self):

        result = PromptDefinition.model_validate(self.prompt)

        self.assertEqual(len(result.examples), 0)

    def test_one_shot(self):

        self.prompt["examples"] = [self.example]

        result = PromptDefinition.model_validate(self.prompt)

        self.assertEqual(len(result.examples), 1)

    def test_few_shot(self):

        self.prompt["examples"] = [
            self.example,
            {
                "input": "What is delivery rate?",
                "output": "A delivery performance metric."
            }
        ]

        result = PromptDefinition.model_validate(self.prompt)

        self.assertEqual(len(result.examples), 2)

    def test_missing_instructions(self):

        del self.prompt["instructions"]

        with self.assertRaises(ValidationError):
            PromptDefinition.model_validate(self.prompt)

    def test_empty_instructions(self):

        self.prompt["instructions"] = "   "

        with self.assertRaises(ValidationError):
            PromptDefinition.model_validate(self.prompt)

    def test_invalid_version(self):

        self.prompt["version"] = "latest"

        with self.assertRaises(ValidationError):
            PromptDefinition.model_validate(self.prompt)

    def test_duplicate_variables(self):

        self.prompt["variables"] = [
            "question",
            "question"
        ]

        with self.assertRaisesRegex(
            ValidationError,
            "Duplicate variables"
        ):
            PromptDefinition.model_validate(self.prompt)

    def test_variable_mismatch(self):

        self.prompt["variables"] = ["customer_id"]

        with self.assertRaisesRegex(
            ValidationError,
            "Variable mismatch"
        ):
            PromptDefinition.model_validate(self.prompt)

    def test_invalid_template_syntax(self):

        self.prompt["user_input_template"] = "${question"

        with self.assertRaisesRegex(
            ValidationError,
            "Invalid template syntax"
        ):
            PromptDefinition.model_validate(self.prompt)

    def test_invalid_example(self):

        self.prompt["examples"] = [
            {"input": "What is GMV?"}
        ]

        with self.assertRaises(ValidationError):
            PromptDefinition.model_validate(self.prompt)

    def test_unexpected_field(self):

        self.prompt["invalid_field"] = "unexpected"

        with self.assertRaises(ValidationError):
            PromptDefinition.model_validate(self.prompt)


if __name__ == "__main__":
    unittest.main()