from app.ai.config import get_llm_config

def main():
    config = get_llm_config()

    # print(config.model)
    print(config.model_dump_json(indent=2))


if __name__ == "__main__":
    main()     