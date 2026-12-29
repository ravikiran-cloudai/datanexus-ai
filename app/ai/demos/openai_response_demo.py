import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

def main():

    model = os.environ["OPENAI_MODEL"]

    with OpenAI(timeout=30.0, max_retries=0) as client:
        response = client.responses.create(
            model=model,
            input="Explain the Bronze, Silver and Gold data layers in three short sentences.",
            reasoning={"effort": "none"},
            max_output_tokens=200,
            store=False
        )

        print("Response ID:", response.id)
        print("Model:", response.model)
        print("Status:", response.status)

        print("\nAI Response:")
        print(response.output_text)

        client.close()





if __name__ == "__main__":
    main()