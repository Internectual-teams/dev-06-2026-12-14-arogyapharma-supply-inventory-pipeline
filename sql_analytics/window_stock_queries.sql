-- Advanced SQL window-function queries for row-level stock distribution and running totals.
-- Designed to align with composite indexes on (category, stock_level DESC, id) and (category, expiry_date, id).

-- name: partitioned_stock_distribution
SELECT
    inv.id,
    inv.product_id,
    inv.category,
    inv.stock_level,
    inv.expiry_date,
    inv.status,
    ROW_NUMBER() OVER (
        PARTITION BY inv.category
        ORDER BY inv.stock_level DESC, inv.id ASC
    ) AS category_row_number,
    RANK() OVER (
        PARTITION BY inv.category
        ORDER BY inv.stock_level DESC
    ) AS category_stock_rank,
    SUM(inv.stock_level) OVER (
        PARTITION BY inv.category
        ORDER BY inv.stock_level DESC, inv.id ASC
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS category_running_stock,
    SUM(inv.stock_level) OVER (
        PARTITION BY inv.category
        ORDER BY inv.stock_level DESC, inv.id ASC
        ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
    ) AS category_total_stock,
    ROUND(
        COALESCE(
            inv.stock_level * 100.0 / NULLIF(
                SUM(inv.stock_level) OVER (
                    PARTITION BY inv.category
                    ORDER BY inv.stock_level DESC, inv.id ASC
                    ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
                ),
                0
            ),
            0.0
        ),
        2
    ) AS category_stock_pct
FROM inventory AS inv
ORDER BY
    inv.category ASC,
    inv.stock_level DESC,
    inv.id ASC;

-- name: expiry_stock_running_totals
WITH category_expiry AS (
    SELECT
        inv.id,
        inv.product_id,
        inv.category,
        inv.stock_level,
        inv.expiry_date,
        inv.status,
        ROW_NUMBER() OVER (
            PARTITION BY inv.category
            ORDER BY inv.expiry_date ASC, inv.id ASC
        ) AS expiry_sequence,
        RANK() OVER (
            PARTITION BY inv.category
            ORDER BY inv.expiry_date ASC
        ) AS expiry_rank,
        SUM(inv.stock_level) OVER (
            PARTITION BY inv.category
            ORDER BY inv.expiry_date ASC, inv.id ASC
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS category_cumulative_expiring_stock
    FROM inventory AS inv
)
SELECT
    ce.id,
    ce.product_id,
    ce.category,
    ce.stock_level,
    ce.expiry_date,
    ce.status,
    ce.expiry_sequence,
    ce.expiry_rank,
    ce.category_cumulative_expiring_stock,
    SUM(ce.stock_level) OVER (
        ORDER BY ce.expiry_date ASC, ce.id ASC
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS global_cumulative_stock
FROM category_expiry AS ce
ORDER BY
    ce.category ASC,
    ce.expiry_date ASC,
    ce.id ASC;
