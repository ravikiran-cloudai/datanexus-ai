import unittest
from unittest.mock import patch

from pydantic import ValidationError

from app.ai.prompts.schemas import PromptRegistry

from app.ai.prompts.loader import load_prompt

from app.ai.prompts.registry import (
    resolve_prompt_version,
    PromptRegistryError
)


class TestPromptRegistry(unittest.TestCase):

    def setUp(self):

        self.registry = PromptRegistry.model_validate({
            "prompts": {
                "analytics": {
                    "active_version": "v1",
                    "versions": ["v1", "v2"]
                }
            }
        })

    @patch("app.ai.prompts.registry.load_registry")
    def test_active_version(self, mock_load):

        mock_load.return_value = self.registry

        self.assertEqual(
            resolve_prompt_version("analytics"),
            "v1"
        )

    @patch("app.ai.prompts.registry.load_registry")
    def test_explicit_version(self, mock_load):

        mock_load.return_value = self.registry

        self.assertEqual(
            resolve_prompt_version("analytics", "v2"),
            "v2"
        )

    @patch("app.ai.prompts.registry.load_registry")
    def test_unregistered_version(self, mock_load):

        mock_load.return_value = self.registry

        with self.assertRaises(PromptRegistryError):
            resolve_prompt_version("analytics", "v9")

    @patch("app.ai.prompts.registry.load_registry")
    def test_unknown_prompt(self, mock_load):

        mock_load.return_value = self.registry

        with self.assertRaises(PromptRegistryError):
            resolve_prompt_version("unknown")

    def test_invalid_active_version(self):

        with self.assertRaises(ValidationError):

            PromptRegistry.model_validate({
                "prompts": {
                    "analytics": {
                        "active_version": "v3",
                        "versions": ["v1", "v2"]
                    }
                }
            })

    def test_load_active_prompt(self):

        prompt = load_prompt("analytics")

        self.assertEqual(prompt.name, "analytics")


if __name__ == "__main__":
    unittest.main()