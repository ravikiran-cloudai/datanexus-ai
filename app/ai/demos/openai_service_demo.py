from app.ai.llm.openai_service import OpenAIService


def main():

    service = OpenAIService()

    try:

        result = service.generate(
            instructions=(
                "You are DataNexus AI, an e-commerce assistant."
            ),
            user_input="Explain three important delivery KPIs."
        )

        print(result.model_dump_json(indent=2))

    finally:
        service.close()


if __name__ == "__main__":
    main()