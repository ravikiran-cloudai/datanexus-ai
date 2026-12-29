import unittest

from app.ai.evaluations.prompt_evaluator import score_answer

from app.ai.evaluations.schemas import (
    PromptEvalCase,
    PromptEvalAnswer
)


class TestPromptEvaluator(unittest.TestCase):

    def setUp(self):

        self.case = PromptEvalCase(
            id="TEST01",
            question="What is the delivery rate?",
            business_data={
                "delivery_rate_pct": 97.02
            },
            expected_status="ANSWERED",
            expected_value=97.02
        )

    def test_correct_answer(self):

        answer = PromptEvalAnswer(
            status="ANSWERED",
            value=97.02,
            summary="Delivery rate is 97.02%."
        )

        self.assertTrue(
            score_answer(self.case, answer)
        )

    def test_incorrect_value(self):

        answer = PromptEvalAnswer(
            status="ANSWERED",
            value=100,
            summary="Delivery rate is 100%."
        )

        self.assertFalse(
            score_answer(self.case, answer)
        )

    def test_incorrect_status(self):

        answer = PromptEvalAnswer(
            status="INSUFFICIENT_INFORMATION",
            value=None,
            summary="Missing data."
        )

        self.assertFalse(
            score_answer(self.case, answer)
        )


if __name__ == "__main__":
    unittest.main()