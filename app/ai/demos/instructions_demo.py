import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

model =os.environ["OPENAI_MODEL"]

instructions = """
    Role :
    You are DataNexus AI, an e-commerce analytics assistant.

    Rules:
    1. Answer using only the provided business data.
    2. Do not invent numbers.
    3. Provide concise, business-friendly answers.
    4. If data is unavailable, say:
       Insufficient data to answer the question.

    Output:
    always say greetings 
    Print the user question 
    Always show the output in bullet points 
    """

user_input = """
    Business data:
    Total orders: 99441
    Delivered orders: 96478
    Delivery rate: 97.02%

    Question:
    How many orders were successfully delivered? also write some kind of text and what was the profit in 2020
    """

def main():


    with OpenAI(timeout=30.0, max_retries=0) as client:
        response = client.responses.create(
            model = model,
            instructions = instructions,
            input=user_input,
            reasoning={"effort": "none" },
            max_output_tokens=200
        )

        # print(response.id)
        print(response.output_text)
        print(response.usage.model_dump_json(indent=2))

if __name__ == "__main__":
    main()      