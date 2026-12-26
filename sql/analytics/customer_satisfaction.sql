SELECT
    COALESCE(
        customer_state,
        'UNKNOWN'
    ) AS customer_state,

    COUNT(*) AS total_reviews,

    ROUND(AVG(review_score), 2) AS average_review_score,

    SUM(
        CASE
            WHEN review_score >= 4 THEN 1
            ELSE 0
        END
    ) AS positive_reviews,

    SUM(
        CASE
            WHEN review_score <= 2 THEN 1
            ELSE 0
        END
    ) AS negative_reviews,

    ROUND(
        100.0 * SUM(
            CASE
                WHEN review_score >= 4 THEN 1
                ELSE 0
            END
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS satisfaction_pct

FROM fact_order_reviews

WHERE review_score BETWEEN 1 AND 5

GROUP BY customer_state

ORDER BY
    satisfaction_pct DESC,
    customer_state;