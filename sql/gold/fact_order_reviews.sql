SELECT
    r._source_record_number AS source_record_number,

    r.review_id,
    r.order_id,

    o.customer_id,
    c.customer_unique_id,
    c.customer_state,

    o.order_status,
    o.order_purchase_timestamp,

    r.review_score,
    r.review_comment_title,
    r.review_comment_message,

    r.review_creation_date,
    r.review_answer_timestamp,

    r._dq_repeated_review_id AS repeated_review_id,

    CASE
        WHEN r.review_score >= 4 THEN 'positive_rating'
        WHEN r.review_score = 3 THEN 'neutral_rating'
        WHEN r.review_score <= 2 THEN 'negative_rating'
        ELSE 'unknown'
    END AS rating_category,

    CASE
        WHEN NULLIF(TRIM(r.review_comment_message), '') IS NOT NULL
            THEN TRUE
        ELSE FALSE
    END AS has_review_comment

FROM order_reviews r

LEFT JOIN orders o
    ON r.order_id = o.order_id

LEFT JOIN customers c
    ON o.customer_id = c.customer_id;