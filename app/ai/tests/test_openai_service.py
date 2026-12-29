import unittest
from types import SimpleNamespace
from unittest.mock import Mock

import httpx2
from openai import APITimeoutError

from app.ai.config import LLMConfig
from app.ai.llm.openai_service import LLMServiceError, OpenAIService


def fake_response(**changes):

    values = {
        "id": "resp_1",
        "model": "test-model",
        "status": "completed",
        "output_text": "Hello",
        "usage": SimpleNamespace(
            input_tokens=3,
            output_tokens=1,
            total_tokens=4
        )
    }
    values.update(changes)

    return SimpleNamespace(**values)


class TestOpenAIService(unittest.TestCase):
    # A fake client is used, so these tests are free and need no API key.

    def setUp(self):

        self.client = Mock()
        self.service = OpenAIService(
            config=LLMConfig(model="test-model"),
            client=self.client
        )

    def generate(self):

        return self.service.generate("Be brief", "Say hello")

    def test_successful_response(self):

        self.client.responses.create.return_value = fake_response()

        result = self.generate()

        self.assertEqual(result.text, "Hello")
        self.assertEqual(result.total_tokens, 4)

        sent = self.client.responses.create.call_args.kwargs
        self.assertEqual(sent["model"], "test-model")
        self.assertEqual(sent["input"], "Say hello")

    def test_incomplete_response(self):

        self.client.responses.create.return_value = fake_response(
            status="incomplete"
        )

        with self.assertRaisesRegex(LLMServiceError, "incomplete"):
            self.generate()

    def test_empty_text(self):

        self.client.responses.create.return_value = fake_response(
            output_text="  "
        )

        with self.assertRaisesRegex(LLMServiceError, "No text"):
            self.generate()

    def test_timeout(self):

        self.client.responses.create.side_effect = APITimeoutError(
            request=httpx2.Request("POST", "https://example.com")
        )

        with self.assertRaisesRegex(LLMServiceError, "timed out"):
            self.generate()

    def test_given_client_is_not_closed(self):

        self.service.close()

        self.client.close.assert_not_called()


if __name__ == "__main__":
    unittest.main()
