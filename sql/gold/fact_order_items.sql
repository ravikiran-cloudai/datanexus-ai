SELECT
    i.order_id,
    i.order_item_id,
    i.product_id,
    i.seller_id,

    o.customer_id,
    c.customer_unique_id,
    c.customer_state,
    c.customer_zip_code_prefix,

    o.order_status,
    o.order_purchase_timestamp,

    i.shipping_limit_date,

    p.product_category_name,

    t.product_category_name_english,

    COALESCE(
        t.product_category_name_english,
        p.product_category_name,
        'Uncategorized'
    ) AS product_category_display_name,

    s.seller_city,
    s.seller_state,
    s.seller_zip_code_prefix,

    i.price AS item_value,
    i.freight_value,

    i.price + i.freight_value AS line_total_value

FROM order_items i

LEFT JOIN orders o
    ON i.order_id = o.order_id

LEFT JOIN customers c
    ON o.customer_id = c.customer_id

LEFT JOIN products p
    ON i.product_id = p.product_id

LEFT JOIN category_translation t
    ON p.product_category_name = t.product_category_name

LEFT JOIN sellers s
    ON i.seller_id = s.seller_id;