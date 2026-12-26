WITH seller_orders AS (

    SELECT DISTINCT
        seller_id,
        order_id
    FROM fact_order_items
    WHERE seller_id IS NOT NULL

),

seller_performance AS (

    SELECT
        s.seller_id,

        COUNT(*) AS total_orders,

        SUM(
            CASE
                WHEN o.order_status = 'delivered' THEN 1
                ELSE 0
            END
        ) AS delivered_orders

    FROM seller_orders s

    INNER JOIN fact_orders o
        ON s.order_id = o.order_id

    GROUP BY s.seller_id

),

ranked_sellers AS (

    SELECT
        seller_id,
        total_orders,
        delivered_orders,

        ROUND(
            100.0 * delivered_orders
            / NULLIF(total_orders, 0),
            2
        ) AS delivery_rate_pct,

        DENSE_RANK() OVER (
            ORDER BY delivered_orders DESC
        ) AS seller_rank

    FROM seller_performance

)

SELECT *
FROM ranked_sellers
ORDER BY seller_rank, seller_id
LIMIT 10;