import numpy as np


def softmax(values):

    exp_values = np.exp(
        values - np.max(values, axis=-1, keepdims=True)
    )

    return exp_values / np.sum(
        exp_values,
        axis=-1,
        keepdims=True
    )


def main():

    scores = np.array([
        [2.0, 1.0, 0.5],
        [1.0, 3.0, 0.8],
        [0.5, 2.0, 3.0]
    ])

    print("Original attention scores:")
    print(scores)

    mask = np.triu(
        np.ones_like(scores, dtype=bool),
        k=1
    )

    masked_scores = np.where(
        mask,
        -np.inf,
        scores
    )

    print("\nMasked scores:")
    print(masked_scores)

    weights = softmax(masked_scores)

    print("\nAttention weights:")
    print(np.round(weights, 4))


if __name__ == "__main__":
    main()