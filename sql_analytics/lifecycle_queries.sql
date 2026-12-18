-- Cohort retention and inventory lifecycle/restocking funnel SQL analytics.
-- Parameterized with :reference_date, :expiry_window_days, :healthy_stock_threshold,
-- and :target_stock_level for deterministic evaluation across snapshots.

-- name: expiry_cohort_retention
WITH cohort_items AS (
    SELECT
        strftime('%Y-%m', inv.expiry_date) AS cohort_month,
        inv.stock_level,
        -- Retained items are unexpired, positive stock, and not marked expired/out_of_stock.
        CASE
            WHEN DATE(inv.expiry_date) >= DATE(:reference_date)
                AND LOWER(inv.status) NOT IN ('expired', 'out_of_stock')
                AND inv.stock_level > 0
            THEN 1
            ELSE 0
        END AS is_retained,
        -- Expiring-soon subset identifies retained items nearing expiry within the window.
        CASE
            WHEN DATE(inv.expiry_date) >= DATE(:reference_date)
                AND julianday(inv.expiry_date) - julianday(:reference_date) <= :expiry_window_days
                AND LOWER(inv.status) NOT IN ('expired', 'out_of_stock')
                AND inv.stock_level > 0
            THEN 1
            ELSE 0
        END AS is_expiring_soon
    FROM inventory AS inv
)
SELECT
    ci.cohort_month,
    COUNT(*) AS cohort_size,
    COALESCE(SUM(ci.stock_level), 0) AS total_cohort_stock,
    COALESCE(SUM(ci.is_retained), 0) AS retained_count,
    COALESCE(SUM(ci.is_expiring_soon), 0) AS expiring_soon_count,
    COUNT(*) - COALESCE(SUM(ci.is_retained), 0) AS lost_or_depleted_count,
    COALESCE(
        SUM(
            CASE
                WHEN ci.is_retained = 1 THEN ci.stock_level
                ELSE 0
            END
        ),
        0
    ) AS retained_stock,
    ROUND(
        COALESCE(SUM(ci.is_retained) * 100.0 / NULLIF(COUNT(*), 0), 0.0),
        2
    ) AS item_retention_pct,
    ROUND(
        COALESCE(
            SUM(
                CASE
                    WHEN ci.is_retained = 1 THEN ci.stock_level
                    ELSE 0
                END
            ) * 100.0 / NULLIF(SUM(ci.stock_level), 0),
            0.0
        ),
        2
    ) AS stock_retention_pct
FROM cohort_items AS ci
GROUP BY ci.cohort_month
ORDER BY ci.cohort_month ASC;

-- name: inventory_lifecycle_funnel
WITH classified_inventory AS (
    SELECT
        inv.stock_level,
        1 AS in_stage_1,
        CASE
            WHEN DATE(inv.expiry_date) >= DATE(:reference_date)
                AND LOWER(inv.status) != 'expired'
            THEN 1
            ELSE 0
        END AS in_stage_2,
        CASE
            WHEN DATE(inv.expiry_date) >= DATE(:reference_date)
                AND LOWER(inv.status) NOT IN ('expired', 'out_of_stock')
                AND inv.stock_level > 0
            THEN 1
            ELSE 0
        END AS in_stage_3,
        CASE
            WHEN DATE(inv.expiry_date) >= DATE(:reference_date)
                AND LOWER(inv.status) = 'active'
                AND inv.stock_level >= :healthy_stock_threshold
            THEN 1
            ELSE 0
        END AS in_stage_4
    FROM inventory AS inv
),
funnel_stages AS (
    SELECT
        1 AS stage_order,
        'Catalogued Inventory' AS stage_name,
        COALESCE(SUM(ci.in_stage_1), 0) AS item_count,
        COALESCE(SUM(ci.stock_level), 0) AS total_units
    FROM classified_inventory AS ci
    UNION ALL
    SELECT
        2 AS stage_order,
        'Unexpired Stock' AS stage_name,
        COALESCE(SUM(ci.in_stage_2), 0) AS item_count,
        COALESCE(SUM(CASE WHEN ci.in_stage_2 = 1 THEN ci.stock_level ELSE 0 END), 0) AS total_units
    FROM classified_inventory AS ci
    UNION ALL
    SELECT
        3 AS stage_order,
        'Available In-Stock' AS stage_name,
        COALESCE(SUM(ci.in_stage_3), 0) AS item_count,
        COALESCE(SUM(CASE WHEN ci.in_stage_3 = 1 THEN ci.stock_level ELSE 0 END), 0) AS total_units
    FROM classified_inventory AS ci
    UNION ALL
    SELECT
        4 AS stage_order,
        'Healthy Active Stock' AS stage_name,
        COALESCE(SUM(ci.in_stage_4), 0) AS item_count,
        COALESCE(SUM(CASE WHEN ci.in_stage_4 = 1 THEN ci.stock_level ELSE 0 END), 0) AS total_units
    FROM classified_inventory AS ci
),
funnel_with_context AS (
    SELECT
        fs.stage_order,
        fs.stage_name,
        fs.item_count,
        fs.total_units,
        LAG(fs.item_count) OVER (
            ORDER BY fs.stage_order ASC
        ) AS prev_stage_count,
        FIRST_VALUE(fs.item_count) OVER (
            ORDER BY fs.stage_order ASC
        ) AS initial_stage_count
    FROM funnel_stages AS fs
)
SELECT
    fwc.stage_order,
    fwc.stage_name,
    fwc.item_count,
    fwc.total_units,
    CASE
        WHEN fwc.stage_order = 1 THEN 0
        ELSE COALESCE(fwc.prev_stage_count - fwc.item_count, 0)
    END AS drop_off_count,
    CASE
        WHEN fwc.stage_order = 1 THEN
            CASE
                WHEN fwc.item_count > 0 THEN 100.0
                ELSE 0.0
            END
        ELSE ROUND(
            COALESCE(fwc.item_count * 100.0 / NULLIF(fwc.prev_stage_count, 0), 0.0),
            2
        )
    END AS step_conversion_pct,
    CASE
        WHEN fwc.stage_order = 1 THEN 0.0
        WHEN COALESCE(fwc.prev_stage_count, 0) = 0 THEN 0.0
        ELSE ROUND(100.0 - (fwc.item_count * 100.0 / fwc.prev_stage_count), 2)
    END AS step_drop_off_pct,
    ROUND(
        COALESCE(fwc.item_count * 100.0 / NULLIF(fwc.initial_stage_count, 0), 0.0),
        2
    ) AS overall_retention_pct
FROM funnel_with_context AS fwc
ORDER BY fwc.stage_order ASC;

-- name: restocking_action_funnel
WITH restock_signals AS (
    SELECT
        inv.category,
        CASE
            WHEN DATE(inv.expiry_date) < DATE(:reference_date)
                OR LOWER(inv.status) = 'expired'
            THEN 'EXPIRY_REPLACEMENT'
            WHEN inv.stock_level = 0
                OR LOWER(inv.status) = 'out_of_stock'
            THEN 'EMERGENCY_RESTOCK'
            WHEN LOWER(inv.status) = 'low_stock'
                OR inv.stock_level < :healthy_stock_threshold
                OR julianday(inv.expiry_date) - julianday(:reference_date) <= :expiry_window_days
            THEN 'PREVENTIVE_RESTOCK'
            ELSE 'HEALTHY_RETAINED'
        END AS action_stage,
        CASE
            WHEN DATE(inv.expiry_date) < DATE(:reference_date)
                OR LOWER(inv.status) = 'expired'
            THEN :target_stock_level
            WHEN inv.stock_level = 0
                OR LOWER(inv.status) = 'out_of_stock'
                OR LOWER(inv.status) = 'low_stock'
                OR inv.stock_level < :healthy_stock_threshold
                OR julianday(inv.expiry_date) - julianday(:reference_date) <= :expiry_window_days
            THEN MAX(:target_stock_level - inv.stock_level, 0)
            ELSE 0
        END AS units_to_order
    FROM inventory AS inv
)
SELECT
    rs.category,
    COUNT(*) AS total_records,
    SUM(CASE WHEN rs.action_stage = 'HEALTHY_RETAINED' THEN 1 ELSE 0 END) AS healthy_count,
    SUM(CASE WHEN rs.action_stage = 'PREVENTIVE_RESTOCK' THEN 1 ELSE 0 END) AS preventive_restock_count,
    SUM(CASE WHEN rs.action_stage = 'EMERGENCY_RESTOCK' THEN 1 ELSE 0 END) AS emergency_restock_count,
    SUM(CASE WHEN rs.action_stage = 'EXPIRY_REPLACEMENT' THEN 1 ELSE 0 END) AS expiry_replacement_count,
    SUM(CASE WHEN rs.action_stage != 'HEALTHY_RETAINED' THEN 1 ELSE 0 END) AS action_required_count,
    COALESCE(SUM(rs.units_to_order), 0) AS total_units_to_order,
    ROUND(
        COALESCE(
            SUM(CASE WHEN rs.action_stage != 'HEALTHY_RETAINED' THEN 1 ELSE 0 END) * 100.0
            / NULLIF(COUNT(*), 0),
            0.0
        ),
        2
    ) AS restock_need_pct
FROM restock_signals AS rs
GROUP BY rs.category
ORDER BY
    total_units_to_order DESC,
    action_required_count DESC,
    rs.category ASC;
