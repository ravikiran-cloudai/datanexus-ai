SELECT
    COALESCE(
        product_category_display_name,
        'Uncategorized'
    ) AS product_category,

    COUNT(*) AS delivered_items,

    COUNT(DISTINCT order_id) AS delivered_orders,

    SUM(item_value) AS delivered_gmv,

    SUM(freight_value) AS total_freight,

    ROUND(AVG(item_value), 2) AS average_item_value

FROM fact_order_items

WHERE order_status = 'delivered'

GROUP BY product_category

ORDER BY
    delivered_gmv DESC,
    product_category

LIMIT 10;