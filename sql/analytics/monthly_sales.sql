WITH monthly_sales AS (

    SELECT
        CAST(
            DATE_TRUNC('month', order_date) AS DATE
        ) AS sales_month,

        SUM(total_orders) AS total_orders,
        SUM(delivered_orders) AS delivered_orders,
        SUM(total_ordered_gmv) AS ordered_gmv,
        SUM(delivered_gmv) AS delivered_gmv

    FROM daily_order_kpis

    GROUP BY sales_month

),

monthly_comparison AS (

    SELECT
        *,

        LAG(sales_month) OVER (
            ORDER BY sales_month
        ) AS previous_month,

        LAG(delivered_gmv) OVER (
            ORDER BY sales_month
        ) AS previous_month_gmv

    FROM monthly_sales

)

SELECT
    sales_month,
    total_orders,
    delivered_orders,
    ordered_gmv,
    delivered_gmv,
    previous_month_gmv,

    CASE
        WHEN sales_month = previous_month + INTERVAL '1 month'
        THEN ROUND(
            100.0 * (delivered_gmv - previous_month_gmv)
            / NULLIF(previous_month_gmv, 0),
            2
        )
    END AS monthly_growth_pct

FROM monthly_comparison

ORDER BY sales_month;