import unittest

from pydantic import BaseModel, ConfigDict

from app.ai.tools.definitions import build_tool_definition


class ValidArgs(BaseModel):

    model_config = ConfigDict(extra="forbid")

    number: int


class InvalidArgs(BaseModel):

    number: int


class DefaultArgs(BaseModel):

    model_config = ConfigDict(extra="forbid")

    number: int = 10


class TestToolDefinitions(unittest.TestCase):

    def test_valid_definition(self):

        result = build_tool_definition(
            "test_tool",
            "A test tool.",
            ValidArgs
        )

        self.assertEqual(result["type"], "function")
        self.assertEqual(result["name"], "test_tool")
        self.assertTrue(result["strict"])

        self.assertEqual(
            result["parameters"]["required"],
            ["number"]
        )

    def test_additional_properties(self):

        with self.assertRaises(ValueError):

            build_tool_definition(
                "test_tool",
                "A test tool.",
                InvalidArgs
            )

    def test_non_required_parameter(self):

        with self.assertRaises(ValueError):

            build_tool_definition(
                "test_tool",
                "A test tool.",
                DefaultArgs
            )


if __name__ == "__main__":
    unittest.main()