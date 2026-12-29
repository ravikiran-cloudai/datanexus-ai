import unittest
from unittest.mock import Mock
from types import SimpleNamespace

import httpx2

from openai import (
    APITimeoutError,
    AuthenticationError
)

from app.ai.config import LLMConfig
from app.ai.llm.openai_service import (
    OpenAIService,
    LLMServiceError
)


class TestOpenAIService(unittest.TestCase):

    def setUp(self):

        self.config = LLMConfig(
            model="gpt-6-luna",
            reasoning_effort="none",
            max_output_tokens=500,
            timeout_seconds=30,
            max_retries=2
        )

        self.client = Mock()

        self.service = OpenAIService(
            config=self.config,
            client=self.client
        )

        self.response = SimpleNamespace(
            model="gpt-6-luna",
            id="resp_test_001",
            status="completed",
            output_text="Delivery rate is 97.02%",
            usage=SimpleNamespace(
                input_tokens=100,
                output_tokens=50,
                total_tokens=150
            )
        )

        self.client.responses.create.return_value = (
            self.response
        )

    def test_successful_response(self):

        result = self.service.generate(
            instructions="You are an analytics assistant.",
            user_input="What is the delivery rate?"
        )

        self.assertEqual(result.provider, "openai")
        self.assertEqual(result.status, "completed")
        self.assertEqual(result.total_tokens, 150)
        self.assertEqual(
            result.text,
            "Delivery rate is 97.02%"
        )

    def test_request_parameters(self):

        self.service.generate(
            instructions="Test instructions",
            user_input="Test question"
        )

        self.client.responses.create.assert_called_once_with(
            model="gpt-6-luna",
            instructions="Test instructions",
            input="Test question",
            reasoning={"effort": "none"},
            max_output_tokens=500,
            store=False
        )

    def test_missing_usage(self):

        self.response.usage = None

        result = self.service.generate(
            "Instructions", "Question"
        )

        self.assertIsNone(result.total_tokens)

    def test_incomplete_response(self):

        self.response.status = "incomplete"

        with self.assertRaises(LLMServiceError):
            self.service.generate(
                "Instructions", "Question"
            )

    def test_empty_response(self):

        self.response.output_text = ""

        with self.assertRaises(LLMServiceError):
            self.service.generate(
                "Instructions", "Question"
            )

    def test_timeout(self):

        request = httpx2.Request(
            "POST",
            "https://api.openai.com/v1/responses"
        )

        self.client.responses.create.side_effect = (
            APITimeoutError(request=request)
        )

        with self.assertRaisesRegex(
            LLMServiceError,
            "LLM request timed out"
        ):
            self.service.generate(
                "Instructions", "Question"
            )

    def test_authentication_error(self):

        request = httpx2.Request(
            "POST",
            "https://api.openai.com/v1/responses"
        )

        response = httpx2.Response(
            401,
            request=request
        )

        self.client.responses.create.side_effect = (
            AuthenticationError(
                "Invalid API key",
                response=response,
                body=None
            )
        )

        with self.assertRaisesRegex(
            LLMServiceError,
            "Authentication failed"
        ):
            self.service.generate(
                "Instructions", "Question"
            )

    def test_external_client_not_closed(self):

        self.service.close()

        self.client.close.assert_not_called()


if __name__ == "__main__":
    unittest.main()