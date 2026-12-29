import unittest

from app.ai.llm.token_budget import (
    count_tokens,
    check_token_budget
)


class TestTokenBudget(unittest.TestCase):

    def test_token_count(self):

        self.assertEqual(count_tokens("Hello"), 1)

    def test_empty_text(self):

        self.assertEqual(count_tokens(""), 0)

    def test_valid_budget(self):

        budget = check_token_budget(
            "Hello",
            context_window=1000,
            reserved_output_tokens=100,
            safety_margin=50
        )

        self.assertTrue(budget.fits)
        self.assertEqual(budget.remaining_tokens, 849)

    def test_exceeded_budget(self):

        budget = check_token_budget(
            "Which state has the highest late delivery percentage?",
            context_window=10,
            reserved_output_tokens=3,
            safety_margin=2
        )

        self.assertFalse(budget.fits)

    def test_invalid_budget(self):

        with self.assertRaises(ValueError):

            check_token_budget(
                "Hello",
                context_window=100,
                reserved_output_tokens=100,
                safety_margin=10
            )


if __name__ == "__main__":
    unittest.main()