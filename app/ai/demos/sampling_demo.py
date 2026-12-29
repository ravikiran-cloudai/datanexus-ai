import numpy as np


def softmax(logits, temperature=1.0):

    if temperature <= 0:
        raise ValueError("Temperature must be positive")

    scaled_logits = logits / temperature

    exp_values = np.exp(
        scaled_logits - np.max(scaled_logits)
    )

    return exp_values / np.sum(exp_values)


def main():

    tokens = [
        "delivered",
        "shipped",
        "canceled",
        "delayed"
    ]

    logits = np.array([3.0, 2.0, 1.0, 0.5])

    for temperature in [0.2, 0.5, 1.0, 2.0]:

        probabilities = softmax(
            logits,
            temperature
        )

        print(f"\nTemperature: {temperature}")

        for token, probability in zip(
            tokens,
            probabilities
        ):

            print(f"{token}: {probability:.2%}")


if __name__ == "__main__":
    main()