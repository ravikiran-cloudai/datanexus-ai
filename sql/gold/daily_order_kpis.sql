SELECT
    CAST(order_purchase_timestamp AS DATE) AS order_date,

    COUNT(*) AS total_orders,

    COUNT(*) FILTER (
        WHERE order_status = 'delivered'
    ) AS delivered_orders,

    COUNT(*) FILTER (
        WHERE order_status = 'canceled'
    ) AS canceled_orders,

    SUM(item_value) AS total_ordered_gmv,

    SUM(item_value) FILTER (
        WHERE order_status = 'delivered'
    ) AS delivered_gmv,

    SUM(freight_value) AS total_freight,

    SUM(payment_value) AS recorded_payment_value,

    ROUND(AVG(item_value), 2) AS average_order_value

FROM fact_orders

GROUP BY order_date

ORDER BY order_date;