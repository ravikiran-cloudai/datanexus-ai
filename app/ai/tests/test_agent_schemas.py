import unittest

from pydantic import ValidationError

from app.ai.agents.schemas import IntentResponse


class TestIntentResponse(unittest.TestCase):

    def test_valid_intent(self):

        result = IntentResponse(
            intent="ANALYTICS",
            requires_clarification=False
        )

        self.assertEqual(
            result.intent,
            "ANALYTICS"
        )

    def test_invalid_intent(self):

        with self.assertRaises(ValidationError):

            IntentResponse(
                intent="UNKNOWN_AGENT",
                requires_clarification=False
            )

    def test_missing_field(self):

        with self.assertRaises(ValidationError):

            IntentResponse(
                intent="ANALYTICS"
            )

    def test_unexpected_field(self):

        with self.assertRaises(ValidationError):

            IntentResponse(
                intent="ANALYTICS",
                requires_clarification=False,
                sql="SELECT * FROM orders"
            )


if __name__ == "__main__":
    unittest.main()