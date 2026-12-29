import tiktoken

def main():

    encoding = tiktoken.get_encoding("o200k_base")

    # text = "Which state has the highest late delivery percentage?"

    # tokens = encoding.encode(text)

    # length = len(text)
    # words = len(text.split())
    # token_count = len(tokens)

    # print("Input Text : ", text)
    # print("Encoding Name:",encoding.name)
    # print("Input Lenght: ", length)
    # print("Input Words ", words)
    # print("Token ID :", tokens)
    # print("Lenght Of Tokens: ", token_count)

    samples = [
        "Hello",
        "hello",
        " Hello",
        "HELLO",
        "DataNexus AI",
        "internationalization",
        "datanexus-ai-silver-process-dev",
        "SELECT COUNT(*) FROM orders;"
    ]

    for text in samples:
        tokens = encoding.encode(text)
        print(text)
        print(tokens)
        print(f"Token count: {len(tokens)}")
        print("-" * 40)
















if __name__ == "__main__":
    main()