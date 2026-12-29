import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()


def main():

    model = os.environ["OPENAI_MODEL"]
    api_key = os.environ["OPENAI_API_KEY"]

    with OpenAI(timeout=30.0,max_retries=0) as client:

        response = client.responses.create(
            model = model,
            reasoning={"effort": "none" },
            input = "Exaplain aws S3 bucket?",
            max_output_tokens=200
       )

        print(response.id)
        print(response.model)
        print(response.status)
        print(response.output_text)
        print(response.usage)


if __name__ == "__main__":
    main()