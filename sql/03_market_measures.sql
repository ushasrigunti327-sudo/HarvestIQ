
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



-- 4. Transaction-to-Erode same-date indicative price comparison
-- Benchmark: Erode RM daily modal price, not the transaction's recorded market.
-- Bulb reference: 88% of Erode modal price when no separate bulb price exists.
-- Unknown turmeric types remain unbenchmarked.
-- Variety/grade equivalence is not verified; results are indicative.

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
erode_prices AS (
    SELECT
        price_date,
        modal_price_rs_qtl,
        market_variety,
        market_grade,
        price_unit,
        COUNT(*) OVER (PARTITION BY price_date) AS match_count
    FROM market_prices_daily
    WHERE LOWER(TRIM(market)) = 'erode rm'
      AND LOWER(TRIM(commodity)) = 'turmeric'
)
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
    p.modal_price_rs_qtl AS erode_modal_price_rs_qtl,

    CASE
        WHEN t.turmeric_type = 'FINGER'
            THEN p.modal_price_rs_qtl
        WHEN t.turmeric_type = 'BULB'
            THEN p.modal_price_rs_qtl * 0.88
        ELSE NULL
    END AS benchmark_price_rs_qtl,

    CASE
        WHEN t.transaction_price_rs_qtl IS NOT NULL
         AND p.modal_price_rs_qtl IS NOT NULL
         AND p.match_count = 1
         AND LOWER(TRIM(COALESCE(p.price_unit, ''))) IN
             ('rs./quintal', 'rs/quintal', 'rs per quintal')
         AND t.turmeric_type IN ('FINGER', 'BULB')
        THEN t.transaction_price_rs_qtl -
            CASE
                WHEN t.turmeric_type = 'FINGER'
                    THEN p.modal_price_rs_qtl
                WHEN t.turmeric_type = 'BULB'
                    THEN p.modal_price_rs_qtl * 0.88
            END
        ELSE NULL
    END AS price_gap_rs_qtl,

    p.market_variety,
    p.market_grade,
    'Erode RM' AS benchmark_market,

    CASE
        WHEN t.txn_date IS NULL
            THEN 'MISSING TRANSACTION DATE'
        WHEN t.quantity_qtl IS NULL OR t.quantity_qtl <= 0
            THEN 'INVALID QUANTITY'
        WHEN t.amount_source IS NULL
            THEN 'MISSING TRANSACTION AMOUNT'
        WHEN p.price_date IS NULL
            THEN 'NO SAME-DATE ERODE PRICE'
        WHEN p.match_count > 1
            THEN 'MULTIPLE ERODE PRICE RECORDS'
        WHEN p.modal_price_rs_qtl IS NULL
            THEN 'MISSING ERODE MODAL PRICE'
        WHEN LOWER(TRIM(COALESCE(p.price_unit, ''))) NOT IN
             ('rs./quintal', 'rs/quintal', 'rs per quintal')
            THEN 'PRICE UNIT NEEDS REVIEW'
        WHEN t.turmeric_type NOT IN ('FINGER', 'BULB')
            THEN 'NO BENCHMARK; TURMERIC TYPE UNKNOWN'
        ELSE 'INDICATIVE; VARIETY AND GRADE NOT VERIFIED'
    END AS comparison_status,

    'Same-date Erode RM benchmark; bulb reference uses 88% of modal '
        || 'price. Agmarknet variety/grade equivalence is not verified.'
        AS limitation

FROM transaction_prices t
LEFT JOIN erode_prices p
    ON p.price_date = t.txn_date;


-- 5. Update BRD measure tracking
UPDATE measure_availability
SET
    status = 'INDICATIVE; GRADE NOT VERIFIED',
    result_table_or_reason =
        'transaction_market_price_comparison uses same-date Erode RM '
        || 'modal prices. Finger uses the modal price; bulb uses 88% '
        || 'when a separate bulb price is unavailable. Unknown types '
        || 'remain unbenchmarked. Variety/grade equivalence is unverified.'
WHERE measure_name = 'Transaction-to-Erode market price gap';
