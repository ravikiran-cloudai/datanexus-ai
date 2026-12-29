import math


def cosine_similarity(vector_a, vector_b):

    if len(vector_a) != len(vector_b):
        raise ValueError("Vector dimensions must match")

    dot_product = sum(
        a * b
        for a, b in zip(vector_a, vector_b)
    )

    magnitude_a = math.sqrt(
        sum(a ** 2 for a in vector_a)
    )

    magnitude_b = math.sqrt(
        sum(b ** 2 for b in vector_b)
    )

    if magnitude_a == 0 or magnitude_b == 0:
        raise ValueError("Zero vector is not supported")

    return dot_product / (magnitude_a * magnitude_b)


def main():

    order_query = [0.9, 0.8, 0.1]

    delivery_query = [0.8, 0.9, 0.1]

    password_query = [0.1, 0.1, 0.9]

    print(
        "Order vs Delivery:",
        round(cosine_similarity(
            order_query, delivery_query
        ), 4)
    )

    print(
        "Order vs Password:",
        round(cosine_similarity(
            order_query, password_query
        ), 4)
    )


if __name__ == "__main__":
    main()