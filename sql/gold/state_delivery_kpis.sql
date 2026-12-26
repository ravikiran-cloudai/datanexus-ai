WITH delivery_classification AS (

    SELECT
        COALESCE(customer_state, 'UNKNOWN') AS customer_state,
        order_status,

        CASE
            WHEN order_status = 'delivered'

                AND order_purchase_timestamp IS NOT NULL

                AND order_delivered_customer_date IS NOT NULL

                AND order_estimated_delivery_date IS NOT NULL

                AND order_delivered_customer_date
                    >= order_purchase_timestamp

                AND CAST(order_estimated_delivery_date AS DATE)
                    >= CAST(order_purchase_timestamp AS DATE)

            THEN CAST(order_delivered_customer_date AS DATE)
                > CAST(order_estimated_delivery_date AS DATE)

            ELSE NULL

        END AS is_late_delivery

    FROM fact_orders
)

SELECT
    customer_state,

    COUNT(*) AS total_orders,

    COUNT(*) FILTER (
        WHERE order_status = 'delivered'
    ) AS delivered_orders,

    COUNT(is_late_delivery) AS eligible_deliveries,

    COUNT(*) FILTER (
        WHERE order_status = 'delivered'
          AND is_late_delivery IS NULL
    ) AS excluded_deliveries,

    COUNT(*) FILTER (
        WHERE is_late_delivery = TRUE
    ) AS late_deliveries,

    COUNT(*) FILTER (
        WHERE is_late_delivery = FALSE
    ) AS on_time_deliveries,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE is_late_delivery = TRUE
        )
        / NULLIF(COUNT(is_late_delivery), 0),
        2
    ) AS late_delivery_pct

FROM delivery_classification

GROUP BY customer_state

ORDER BY late_delivery_pct DESC NULLS LAST;