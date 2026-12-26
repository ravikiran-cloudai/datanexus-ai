SELECT
    customer_state,
    total_orders,
    delivered_orders,
    eligible_deliveries,
    excluded_deliveries,
    late_deliveries,
    on_time_deliveries,
    ROUND(late_delivery_pct, 2) AS late_delivery_pct

FROM state_delivery_kpis

ORDER BY
    late_delivery_pct DESC NULLS LAST,
    eligible_deliveries DESC,
    customer_state;