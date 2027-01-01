
-- Purpose: Calculate documented transaction-level financial measures.
-- Source: transactions_clean.
-- Price method: weighted average = total amount / total quantity in quintals.
-- Limitation: market-price comparisons, inventory valuation, and FIFO holding
-- gain require verified market matches and opening-stock/lot information.
-- Do not interpret UNKNOWN turmeric types as finger or bulb.

CREATE OR REPLACE TABLE purchase_price_monthly AS
SELECT
    DATE_TRUNC('month', txn_date)::DATE AS txn_month,
    turmeric_type,
    grade,
    COUNT(*) AS transaction_count,
    SUM(quantity_qtl) AS total_quantity_qtl,
    SUM(amount_source) AS total_amount_rs,
    SUM(amount_source) / NULLIF(SUM(quantity_qtl), 0)
        AS weighted_avg_purchase_price_rs_qtl,
    AVG(rate_source) AS simple_avg_source_rate_rs_qtl
FROM transactions_clean
WHERE txn_type = 'PURCHASE'
  AND txn_date IS NOT NULL
  AND quantity_qtl > 0
  AND amount_source IS NOT NULL
GROUP BY 1, 2, 3;

CREATE OR REPLACE TABLE sale_price_by_buyer AS
SELECT
    DATE_TRUNC('month', t.txn_date)::DATE AS txn_month,
    NULLIF(TRIM(json_extract_string(r.source_row_json, '$.PARTY_CODE')), '')
        AS buyer_code,
    t.turmeric_type,
    t.grade,
    COUNT(*) AS transaction_count,
    SUM(t.quantity_qtl) AS total_quantity_qtl,
    SUM(t.amount_source) AS total_amount_rs,
    SUM(t.amount_source) / NULLIF(SUM(t.quantity_qtl), 0)
        AS weighted_avg_sale_price_rs_qtl
FROM transactions_clean t
JOIN raw_transactions r
  ON t.source_file = r.source_file
 AND t.source_row_number = r.source_row_number
WHERE t.txn_type = 'SALE'
  AND t.txn_date IS NOT NULL
  AND t.quantity_qtl > 0
  AND t.amount_source IS NOT NULL
GROUP BY 1, 2, 3, 4;

CREATE OR REPLACE TABLE payment_delay AS
SELECT
    txn_no,
    txn_date AS sale_date,
    pay_date,
    DATE_DIFF('day', txn_date, pay_date) AS payment_delay_days,
    CASE
        WHEN pay_date IS NULL THEN 'MISSING_PAYMENT_DATE'
        WHEN pay_date < txn_date THEN 'PAYMENT_BEFORE_SALE_REVIEW'
        ELSE 'CALCULATED'
    END AS calculation_status
FROM transactions_clean
WHERE txn_type = 'SALE';

-- Movement summary only: this is not an actual stock balance.
CREATE OR REPLACE TABLE monthly_stock_movements AS
SELECT
    DATE_TRUNC('month', txn_date)::DATE AS txn_month,
    turmeric_type,
    crop_year,
    SUM(CASE WHEN txn_type = 'PURCHASE' THEN quantity_qtl ELSE 0 END)
        AS purchased_qtl,
    SUM(CASE WHEN txn_type = 'SALE' THEN quantity_qtl ELSE 0 END)
        AS sold_qtl,
    SUM(CASE
        WHEN txn_type = 'PURCHASE' THEN quantity_qtl
        WHEN txn_type = 'SALE' THEN -quantity_qtl
        ELSE 0
    END) AS net_movement_qtl,
    'OPENING STOCK NOT VERIFIED; MOVEMENT IS NOT INVENTORY BALANCE'
        AS stock_status
FROM transactions_clean
WHERE txn_date IS NOT NULL
GROUP BY 1, 2, 3;

-- BRD tracking table: explicit unavailable status rather than fabricated values.
CREATE OR REPLACE TABLE measure_availability AS
SELECT *
FROM (VALUES
    ('Purchase price by type/grade/month', 'AVAILABLE',
     'purchase_price_monthly'),
    ('Sale price by buyer/type/month', 'AVAILABLE',
     'sale_price_by_buyer'),
    ('Sale payment delay', 'PARTIALLY AVAILABLE',
     'payment_delay'),
    ('Monthly stock movements', 'AVAILABLE AS MOVEMENTS ONLY',
     'monthly_stock_movements'),
    ('Actual opening and closing stock', 'NOT VERIFIABLE',
     'Opening stock and reconciled inventory balances are not confirmed'),
    ('FIFO holding gain after costs', 'NOT VERIFIABLE',
     'Verified opening inventory, lot allocation, and cost basis are unavailable'),
    ('Transaction-to-Erode market price gap', 'NOT YET VERIFIED',
     'Exact market/date/type/grade matching must be validated before comparison'),
    ('Weekly arrivals versus daily modal price', 'SOURCE COVERAGE LIMITED',
     'Available Agmarknet Erode data begins 2026-03-25')
) AS v(measure_name, status, result_table_or_reason);
-- Financial data quality: flag source amount/rate inconsistencies.
-- This is a review flag, not proof that a source transaction is wrong.
-- Assumes rate is per quintal and amount is the transaction total.
-- Do not modify source values based on this check alone.

CREATE OR REPLACE TABLE financial_consistency_review AS
SELECT
    txn_no,
    txn_date,
    txn_type,
    turmeric_type,
    grade,
    quantity_source,
    source_unit,
    quantity_qtl,
    rate_source,
    amount_source,
    quantity_qtl * rate_source AS expected_amount_from_rate,
    amount_source - (quantity_qtl * rate_source) AS amount_difference,
    CASE
        WHEN quantity_qtl IS NULL OR quantity_qtl <= 0
            THEN 'REVIEW_INVALID_QUANTITY'
        WHEN rate_source IS NULL OR amount_source IS NULL
            THEN 'REVIEW_MISSING_RATE_OR_AMOUNT'
        WHEN ABS(amount_source - quantity_qtl * rate_source)
             > GREATEST(1.0, ABS(amount_source) * 0.01)
            THEN 'REVIEW_RATE_AMOUNT_MISMATCH'
        ELSE 'PASS_DIAGNOSTIC_ONLY'
    END AS consistency_status,
    source_file,
    source_row_number
FROM transactions_clean;