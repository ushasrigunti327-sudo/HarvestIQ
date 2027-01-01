
-- Purpose: Build daily Agmarknet market tables, weekly arrivals-price
-- summaries, and transaction-to-market price comparison results.
-- Inputs: agmarknet_prices_raw, agmarknet_arrivals_raw,
--         transactions_clean.
-- Source coverage: Erode market data begins 2026-03-25.
-- Price gap: transaction amount / quantity in quintals minus daily
--            Agmarknet modal price, matched by exact date and market.
-- Limitation: Market variety and grade are not verified against the
--             client's finger/bulb and polished/unpolished categories.
--             Price gaps are indicative, not BRD-verified comparisons.

-- 1. Daily market prices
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


-- 2. Daily market arrivals
CREATE OR REPLACE TABLE market_arrivals_daily AS
SELECT
    TRY_CAST("Arrival Date" AS DATE) AS arrival_date,
    TRIM("Market") AS market,
    TRIM("Commodity") AS commodity,

    TRY_CAST(
        REPLACE(TRIM(CAST("Arrival Quantity" AS VARCHAR)), ',', '')
        AS DOUBLE
    ) AS arrival_quantity,

    TRIM("Arrival Unit") AS arrival_unit,
    'Agmarknet Erode cleaned source' AS source_name

FROM agmarknet_arrivals_raw
WHERE TRY_CAST("Arrival Date" AS DATE) IS NOT NULL;


-- 3. Weekly arrivals and daily modal-price summary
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
        COUNT(modal_price_rs_qtl) AS price_days
    FROM market_prices_daily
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
        WHEN COALESCE(p.price_days, 0) = 0
            THEN 'NO PRICE DATA FOR WEEK'
        ELSE 'CALCULATED FROM AVAILABLE DAILY RECORDS'
    END AS result_status

FROM arrivals a
LEFT JOIN prices p
    ON a.week_start = p.week_start
   AND LOWER(TRIM(a.market)) = LOWER(TRIM(p.market))
   AND LOWER(TRIM(a.commodity)) = LOWER(TRIM(p.commodity));


-- 4. Transaction-to-market price comparison
-- Use actual amount / converted quantity, not source RATE alone.
-- Market/date match is necessary but does not prove type/grade equivalence.
CREATE OR REPLACE TABLE transaction_market_price_comparison AS
WITH transaction_prices AS (
    SELECT
        txn_no,
        txn_date,
        txn_type,
        turmeric_type,
        grade,
        market AS transaction_market,
        quantity_qtl,
        amount_source,

        amount_source / NULLIF(quantity_qtl, 0)
            AS transaction_price_rs_qtl

    FROM transactions_clean
),
market_matches AS (
    SELECT
        t.txn_no,
        t.txn_date,
        t.txn_type,
        t.turmeric_type,
        t.grade,
        t.transaction_market,
        t.quantity_qtl,
        t.amount_source,
        t.transaction_price_rs_qtl,

        p.modal_price_rs_qtl AS matched_modal_price_rs_qtl,
        p.market_variety,
        p.market_grade,
        p.price_unit,

        COUNT(p.price_date) OVER (
            PARTITION BY t.txn_no, t.txn_date, t.txn_type,
                         t.transaction_market, t.transaction_price_rs_qtl
        ) AS match_count

    FROM transaction_prices t
    LEFT JOIN market_prices_daily p
        ON p.price_date = t.txn_date
       AND LOWER(TRIM(p.market)) = LOWER(TRIM(t.transaction_market))
       AND LOWER(TRIM(p.commodity)) = 'turmeric'
)
SELECT
    txn_no,
    txn_date,
    txn_type,
    turmeric_type,
    grade,
    transaction_market,
    quantity_qtl,
    amount_source,
    transaction_price_rs_qtl,
    matched_modal_price_rs_qtl,

    CASE
        WHEN transaction_price_rs_qtl IS NOT NULL
         AND matched_modal_price_rs_qtl IS NOT NULL
         AND match_count = 1
         AND LOWER(TRIM(COALESCE(price_unit, ''))) IN
             ('rs./quintal', 'rs/quintal', 'rs per quintal')
        THEN transaction_price_rs_qtl - matched_modal_price_rs_qtl
        ELSE NULL
    END AS price_gap_rs_qtl,

    market_variety,
    market_grade,

    CASE
        WHEN txn_date IS NULL
            THEN 'MISSING TRANSACTION DATE'
        WHEN transaction_market IS NULL
          OR TRIM(transaction_market) = ''
            THEN 'MISSING TRANSACTION MARKET'
        WHEN quantity_qtl IS NULL OR quantity_qtl <= 0
            THEN 'INVALID QUANTITY'
        WHEN amount_source IS NULL
            THEN 'MISSING TRANSACTION AMOUNT'
        WHEN match_count = 0
            THEN 'NO EXACT MARKET AND DATE MATCH'
        WHEN match_count > 1
            THEN 'MULTIPLE MARKET PRICE MATCHES'
        WHEN matched_modal_price_rs_qtl IS NULL
            THEN 'MISSING MODAL PRICE'
        WHEN LOWER(TRIM(COALESCE(price_unit, ''))) NOT IN
             ('rs./quintal', 'rs/quintal', 'rs per quintal')
            THEN 'PRICE UNIT NEEDS REVIEW'
        WHEN turmeric_type NOT IN ('FINGER', 'BULB')
            THEN 'INDICATIVE GAP; TURMERIC TYPE UNVERIFIED'
        ELSE 'INDICATIVE GAP; VARIETY AND GRADE UNVERIFIED'
    END AS comparison_status,

    'Exact market/date match only; verify turmeric type and grade before '
        || 'using the gap as a BRD-compliant comparison'
        AS limitation

FROM market_matches;


-- 5. Update the existing BRD measure tracker
-- Exact market/date matching currently produces no verified price gaps.
-- Do not infer aliases between transaction and Agmarknet market names.
UPDATE measure_availability
SET
    status = 'UNAVAILABLE; NO EXACT MARKET/DATE MATCH',
    result_table_or_reason =
        'transaction_market_price_comparison contains 2476 transaction '
        || 'rows, but no exact transaction-market/date matches were found. '
        || 'Transaction market names differ from Agmarknet market names. '
        || 'Confirm an approved market mapping and verify turmeric type '
        || 'and grade before calculating BRD-compliant price gaps.'
WHERE measure_name = 'Transaction-to-Erode market price gap';