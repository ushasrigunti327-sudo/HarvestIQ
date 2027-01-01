
-- Purpose: Build a typed clean transaction table from loaded raw records.
-- Source: raw_transactions.source_row_json.
-- Scope: Standardise dates, numeric fields, units, crop years, and categories.
-- Note: Market-price matching and financial measures are separate SQL tasks.
-- Assumption: One bag is treated as 70 kg, pending confirmation.

CREATE OR REPLACE TABLE transactions_clean AS
SELECT
    NULLIF(TRIM(json_extract_string(source_row_json, '$.TXN_NO')), '') AS txn_no,

    COALESCE(
        TRY_STRPTIME(NULLIF(TRIM(json_extract_string(source_row_json, '$.TXN_DATE')), ''), '%d-%m-%Y'),
        TRY_STRPTIME(NULLIF(TRIM(json_extract_string(source_row_json, '$.TXN_DATE')), ''), '%Y-%m-%d'),
        TRY_STRPTIME(NULLIF(TRIM(json_extract_string(source_row_json, '$.TXN_DATE')), ''), '%d/%m/%y'),
        TRY_STRPTIME(NULLIF(TRIM(json_extract_string(source_row_json, '$.TXN_DATE')), ''), '%d-%b-%y')
    )::DATE AS txn_date,

    CASE
        WHEN UPPER(TRIM(json_extract_string(source_row_json, '$.TYPE')))
             IN ('PUR', 'PURCHASE', 'KHARID') THEN 'PURCHASE'
        WHEN UPPER(TRIM(json_extract_string(source_row_json, '$.TYPE')))
             IN ('SALE', 'DESP') THEN 'SALE'
        ELSE 'REVIEW'
    END AS txn_type,

    CASE
        WHEN LOWER(COALESCE(json_extract_string(source_row_json, '$.REMARKS'), ''))
            LIKE '%mixed finger bulb%' THEN 'UNKNOWN'
        WHEN LOWER(COALESCE(json_extract_string(source_row_json, '$.VARIETY'), ''))
             LIKE '%bulb%' THEN 'BULB'
        WHEN LOWER(COALESCE(json_extract_string(source_row_json, '$.VARIETY'), ''))
             LIKE '%fngr%'
          OR LOWER(COALESCE(json_extract_string(source_row_json, '$.VARIETY'), ''))
             LIKE '%finger%' THEN 'FINGER'
        ELSE 'UNKNOWN'
    END AS turmeric_type,

    COALESCE(
        NULLIF(TRIM(json_extract_string(source_row_json, '$.GRADE')), ''),
        'Unknown'
    ) AS grade,

    TRY_CAST(NULLIF(TRIM(json_extract_string(source_row_json, '$.QTY')), '') AS DOUBLE)
        AS quantity_source,

    UPPER(TRIM(json_extract_string(source_row_json, '$.UNIT'))) AS source_unit,

    CASE
        WHEN UPPER(TRIM(json_extract_string(source_row_json, '$.UNIT'))) = 'QTL'
            THEN TRY_CAST(NULLIF(TRIM(json_extract_string(source_row_json, '$.QTY')), '') AS DOUBLE)
        WHEN UPPER(TRIM(json_extract_string(source_row_json, '$.UNIT'))) = 'KG'
            THEN TRY_CAST(NULLIF(TRIM(json_extract_string(source_row_json, '$.QTY')), '') AS DOUBLE) / 100.0
        WHEN UPPER(TRIM(json_extract_string(source_row_json, '$.UNIT'))) = 'BAGS'
            THEN TRY_CAST(NULLIF(TRIM(json_extract_string(source_row_json, '$.QTY')), '') AS DOUBLE) * 0.7
        ELSE NULL
    END AS quantity_qtl,

    TRY_CAST(NULLIF(TRIM(json_extract_string(source_row_json, '$.RATE')), '') AS DOUBLE)
        AS rate_source,

    TRY_CAST(NULLIF(TRIM(json_extract_string(source_row_json, '$.AMOUNT')), '') AS DOUBLE)
        AS amount_source,

    NULLIF(TRIM(json_extract_string(source_row_json, '$.MARKET')), '') AS market,

    CASE
        WHEN LOWER(TRIM(json_extract_string(source_row_json, '$.CROP_YEAR'))) = 'new'
            THEN '2025-26'
        WHEN LOWER(TRIM(json_extract_string(source_row_json, '$.CROP_YEAR'))) = 'old'
            THEN '2024-25'
        ELSE 'Unknown'
    END AS crop_year,

    COALESCE(
        TRY_STRPTIME(NULLIF(TRIM(json_extract_string(source_row_json, '$.PAY_DATE')), ''), '%d-%b-%y'),
        TRY_STRPTIME(NULLIF(TRIM(json_extract_string(source_row_json, '$.PAY_DATE')), ''), '%d-%m-%Y'),
        TRY_STRPTIME(NULLIF(TRIM(json_extract_string(source_row_json, '$.PAY_DATE')), ''), '%Y-%m-%d'),
        TRY_STRPTIME(NULLIF(TRIM(json_extract_string(source_row_json, '$.PAY_DATE')), ''), '%d/%m/%y')
    )::DATE AS pay_date,

    source_file,
    source_row_number

FROM raw_transactions
WHERE status = 'loaded';
