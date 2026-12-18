CREATE TABLE IF NOT EXISTS inventory (
    product_id TEXT PRIMARY KEY,
    category TEXT NOT NULL,
    stock_level INTEGER NOT NULL,
    expiry_date TEXT NOT NULL,
    status TEXT NOT NULL
);

-- Total stock by medicine category
SELECT
    category,
    SUM(stock_level) AS total_stock,
    COUNT(*) AS product_count
FROM inventory
GROUP BY category
ORDER BY total_stock DESC;

-- Products with low or zero stock
SELECT
    product_id,
    category,
    stock_level,
    status
FROM inventory
WHERE status IN ('low_stock', 'out_of_stock')
ORDER BY stock_level ASC;

-- Expired medicines
SELECT
    product_id,
    category,
    expiry_date
FROM inventory
WHERE expiry_date < DATE('now')
ORDER BY expiry_date ASC;

-- Overall inventory summary
SELECT
    COUNT(*) AS total_products,
    SUM(stock_level) AS total_stock
FROM inventory;