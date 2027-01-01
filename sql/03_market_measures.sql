-- Purpose: Build market analytics and transaction-to-market comparison results.
-- Inputs: agmarknet_prices_raw and agmarknet_arrivals_raw.
-- Source coverage: Erode market data currently begins 2026-03-25.
-- Price comparison rule: match exact date and market; do not assume
-- Agmarknet variety/grade labels are equivalent to transaction categories.
-- Unverified comparisons remain unavailable rather than receiving invented values.

CREATE OR REPLACE TABLE market_prices_daily AS
SELECT
    TRY_CAST("Price Date" AS DATE) AS price_date,
    TRIM("Market") AS market,
    TRIM("Commodity") AS commodity,
    TRIM("Variety") AS market_variety,
    TRIM("Grade") AS market_grade,
    TRY_CAST(
        REPLACE(REPLACE(TRIM(CAST("Min Price" AS VARCHAR)), ',', ''), '₹', '')
        AS DOUBLE
    ) AS min_price_rs_qtl,
    TRY_CAST(
        REPLACE(REPLACE(TRIM(CAST("Max Price" AS VARCHAR)), ',', ''), '₹', '')
        AS DOUBLE
    ) AS max_price_rs_qtl,
    TRY_CAST(
        REPLACE(REPLACE(TRIM(CAST("Modal Price" AS VARCHAR)), ',', ''), '₹', '')
        AS DOUBLE
    ) AS modal_price_rs_qtl,
    TRIM("Price Unit") AS price_unit,
    'Agmarknet Erode cleaned source' AS source_name
FROM agmarknet_prices_raw
WHERE TRY_CAST("Price Date" AS DATE) IS NOT NULL;

CREATE OR REPLACE TABLE market_arrivals_daily AS
SELECT
    TRY_CAST("Arrival Date" AS DATE) AS arrival_date,
    TRIM("Market") AS market,
    TRIM("Commodity") AS commodity,
    TRY_CAST(
        REPLACE(
            TRIM(CAST("Arrival Quantity" AS VARCHAR)),
            ',', ''
        ) AS DOUBLE
    ) AS arrival_quantity,
    TRIM("Arrival Unit") AS arrival_unit,
    'Agmarknet Erode cleaned source' AS source_name
FROM agmarknet_arrivals_raw
WHERE TRY_CAST("Arrival Date" AS DATE) IS NOT NULL;

CREATE OR REPLACE TABLE weekly_arrivals_vs_prices AS
WITH arrivals AS (
    SELECT
        DATE_TRUNC('week', arrival_date)::DATE AS week_start,
        market,
        commodity,
        SUM(arrival_quantity) AS total_arrivals,
        MIN(arrival_unit) AS arrival_unit,
        COUNT(*) AS arrival_days
    FROM market_arrivals_daily
    GROUP BY 1, 2, 3
),
prices AS (
    SELECT
        DATE_TRUNC('week', price_date)::DATE AS week_start,
        market,
        commodity,
        AVG(modal_price_rs_qtl) AS avg_daily_modal_price_rs_qtl,
        MIN(modal_price_rs_qtl) AS min_daily_modal_price_rs_qtl,
        MAX(modal_price_rs_qtl) AS max_daily_modal_price_rs_qtl,
        COUNT(*) AS price_days
    FROM market_prices_daily
    WHERE modal_price_rs_qtl IS NOT NULL
    GROUP BY 1, 2, 3
)
SELECT
    a.week_start,
    a.market,
    a.commodity,
    a.total_arrivals,
    a.arrival_unit,
    a.arrival_days,
    p.avg_daily_modal_price_rs_qtl,
    p.min_daily_modal_price_rs_qtl,
    p.max_daily_modal_price_rs_qtl,
    COALESCE(p.price_days, 0) AS price_days,
    CASE
        WHEN p.price_days IS NULL THEN 'NO PRICE DATA FOR WEEK'
        ELSE 'CALCULATED FROM AVAILABLE DAILY RECORDS'
    END AS result_status
FROM arrivals a
LEFT JOIN prices p
  ON a.week_start = p.week_start
 AND a.market = p.market
 AND a.commodity = p.commodity;

CREATE OR REPLACE TABLE transaction_market_price_comparison AS
SELECT
    t.txn_no,
    t.txn_date,
    t.txn_type,
    t.turmeric_type,
    t.grade,
    t.market AS transaction_market,
    t.quantity_qtl,
    t.amount_source,
    CAST(NULL AS DOUBLE) AS matched_modal_price_rs_qtl,
    CAST(NULL AS DOUBLE) AS price_gap_rs_qtl,
    CASE
        WHEN t.turmeric_type NOT IN ('FINGER', 'BULB')
            THEN 'UNVERIFIED TURMERIC TYPE'
        WHEN t.market IS NULL OR TRIM(t.market) = ''
            THEN 'MISSING TRANSACTION MARKET'
        WHEN NOT EXISTS (
            SELECT 1
            FROM market_prices_daily p
            WHERE p.price_date = t.txn_date
              AND LOWER(TRIM(p.market)) = LOWER(TRIM(t.market))
        )
            THEN 'NO EXACT MARKET AND DATE MATCH'
        ELSE 'VARIETY AND GRADE CROSSWALK REQUIRED'
    END AS comparison_status,
    'Exact type and grade crosswalk not verified; price gap not calculated'
        AS limitation
FROM transactions_clean t;