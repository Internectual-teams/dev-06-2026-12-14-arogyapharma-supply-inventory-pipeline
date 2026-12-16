-- Advanced SQL analytics queries for ranking medicine categories by stock volume.
-- Compatible with SQLite 3.25+ (CTEs, correlated/scalar subqueries, window functions).

-- name: rank_categories_by_stock_volume
WITH category_metrics AS (
    SELECT
        inv.category AS category,
        COUNT(*) AS total_records,
        COUNT(DISTINCT inv.product_id) AS distinct_products,
        COALESCE(SUM(inv.stock_level), 0) AS total_stock,
        ROUND(COALESCE(AVG(inv.stock_level), 0.0), 2) AS avg_stock_per_record,
        COALESCE(MIN(inv.stock_level), 0) AS min_stock,
        COALESCE(MAX(inv.stock_level), 0) AS max_stock,
        -- Subquery for conditional aggregation: stock currently marked active.
        (
            SELECT
                COALESCE(SUM(i_act.stock_level), 0)
            FROM inventory AS i_act
            WHERE i_act.category = inv.category
                AND LOWER(i_act.status) = 'active'
        ) AS active_stock,
        -- Subquery for conditional aggregation: stock in at-risk statuses.
        (
            SELECT
                COALESCE(SUM(i_risk.stock_level), 0)
            FROM inventory AS i_risk
            WHERE i_risk.category = inv.category
                AND LOWER(i_risk.status) IN ('low_stock', 'out_of_stock', 'expired')
        ) AS at_risk_stock,
        -- Subquery for conditional aggregation: count of zero-stock records.
        (
            SELECT
                COUNT(*)
            FROM inventory AS i_zero
            WHERE i_zero.category = inv.category
                AND i_zero.stock_level = 0
        ) AS zero_stock_count
    FROM inventory AS inv
    GROUP BY inv.category
),
category_shares AS (
    SELECT
        cm.category,
        cm.total_records,
        cm.distinct_products,
        cm.total_stock,
        cm.avg_stock_per_record,
        cm.min_stock,
        cm.max_stock,
        cm.active_stock,
        cm.at_risk_stock,
        cm.zero_stock_count,
        -- Scalar subquery calculates global stock while guarding against division by zero.
        ROUND(
            COALESCE(
                cm.total_stock * 100.0 / (
                    SELECT
                        NULLIF(SUM(i_all.stock_level), 0)
                    FROM inventory AS i_all
                ),
                0.0
            ),
            2
        ) AS stock_share_pct
    FROM category_metrics AS cm
)
SELECT
    cs.category,
    cs.total_records,
    cs.distinct_products,
    cs.total_stock,
    cs.avg_stock_per_record,
    cs.min_stock,
    cs.max_stock,
    cs.active_stock,
    cs.at_risk_stock,
    cs.zero_stock_count,
    cs.stock_share_pct,
    RANK() OVER (
        ORDER BY cs.total_stock DESC
    ) AS stock_rank,
    DENSE_RANK() OVER (
        ORDER BY cs.total_stock DESC
    ) AS dense_stock_rank
FROM category_shares AS cs
ORDER BY
    cs.total_stock DESC,
    cs.distinct_products DESC,
    cs.category ASC;

-- name: filter_above_average_categories
WITH category_totals AS (
    SELECT
        inv.category AS category,
        COUNT(*) AS total_records,
        COALESCE(SUM(inv.stock_level), 0) AS total_stock,
        -- Subquery for conditional aggregation: count of active inventory rows.
        (
            SELECT
                COUNT(*)
            FROM inventory AS i_act
            WHERE i_act.category = inv.category
                AND LOWER(i_act.status) = 'active'
        ) AS active_record_count
    FROM inventory AS inv
    GROUP BY inv.category
)
SELECT
    ct.category,
    ct.total_records,
    ct.total_stock,
    ct.active_record_count,
    ROUND(
        (
            SELECT
                AVG(ct_avg.total_stock)
            FROM category_totals AS ct_avg
        ),
        2
    ) AS overall_avg_category_stock,
    RANK() OVER (
        ORDER BY ct.total_stock DESC
    ) AS stock_rank
FROM category_totals AS ct
WHERE ct.total_stock > (
    SELECT
        AVG(ct_filter.total_stock)
    FROM category_totals AS ct_filter
)
ORDER BY
    ct.total_stock DESC,
    ct.category ASC;
