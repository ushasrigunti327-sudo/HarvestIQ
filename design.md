# HarvestIQ – Design Document

## 1. Project Overview

- **Project:** HarvestIQ Phase 1
- **Client:** Bhavani Turmeric Traders
- **Purpose:** Build a repeatable data-processing and analytics workflow for turmeric transactions, market prices, arrivals, payment delays, stock movements, and market comparisons.
- **Transaction period:** December 2025 to November 2026.
- **Primary public market data source:** Agmarknet.
- **Database:** DuckDB.
- **Processing:** Python, pandas, and SQL.
- **Document status:** Revised Draft – Pending Client Approval.

This document describes the implemented processing rules, result tables, business measures, assumptions, and outstanding data limitations. A result table existing does not necessarily mean that every business measure is fully verified.

## 2. Data Flow

1. Preserve original monthly transaction CSV files unchanged.
2. Load the twelve monthly transaction files into the raw transaction table.
3. Retain source file names, source row numbers, original source values, and transaction status.
4. Standardize transaction dates, transaction types, quantities, units, turmeric type, grade, crop year, rates, amounts, and payment dates.
5. Keep unknown or incomplete classifications explicitly marked as Unknown.
6. Validate transaction data and document data-quality issues.
7. Load available public daily market prices and arrivals.
8. Generate financial, stock-movement, market, and payment-delay result tables using SQL.
9. Validate result-table row counts, missing values, matching status, and known limitations.
10. Publish only documented, privacy-safe outputs and reports.

### Current Processing Rules

- Raw transaction records are not edited to make the analysis appear complete.
- Transaction types are standardized into PURCHASE and SALE where recognized.
- Quantities are converted into quintals using the implemented unit conversion rules.
- One bag is currently treated as 70 kg. This remains an assumption pending confirmation.
- New crop is mapped to 2025-26 and Old crop to 2024-25.
- Mixed finger and bulb records explicitly identified by the current cleaning rule remain UNKNOWN. They must not be silently classified as bulb unless the confirmed client rule is implemented and validated for those records.
- Missing or uncertain turmeric classifications remain UNKNOWN.
- The original purchase condition must not be overwritten by later polishing activity.
- Financial measures use transaction amounts and converted quantities where applicable.
- Missing payment dates, incomplete party codes, and unmatched market prices remain visible in the results.
- The transaction-to-Erode comparison uses a same-date Erode RM benchmark, not an inferred match to the transaction's recorded market.
- Financial amount/rate consistency checks are diagnostic only. Flagged source values are not automatically changed.

## 3. Database and Result Tables

| Table                                 | SQL file                                                                 | Purpose                                                                                                                                                                              |
| ------------------------------------- | ------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `raw_transactions`                    | Monthly loading workflow                                                 | Retains original transaction-row data, source identifiers, and loading status.                                                                                                       |
| `transactions_clean`                  | `sql/01_clean_transactions.sql`                                          | Standardized transaction dates, types, quantities, prices, turmeric type, grade, crop year, and payment dates.                                                                       |
| `purchase_price_monthly`              | `sql/02_financial_measures.sql`                                          | Monthly purchase price by turmeric type and grade.                                                                                                                                   |
| `sale_price_by_buyer`                 | `sql/02_financial_measures.sql`                                          | Monthly sale price grouped by buyer code, turmeric type, and grade.                                                                                                                  |
| `payment_delay`                       | `sql/02_financial_measures.sql`                                          | Sale dates, payment dates, delay in days, and calculation status.                                                                                                                    |
| `monthly_stock_movements`             | `sql/02_financial_measures.sql`                                          | Monthly purchases, sales, and net movement by turmeric type and crop year. This is not a physical inventory balance.                                                                 |
| `measure_availability`                | `sql/02_financial_measures.sql`, updated by `sql/03_market_measures.sql` | Tracks measure availability and explains limitations.                                                                                                                                |
| `financial_consistency_review`        | `sql/02_financial_measures.sql`                                          | Flags transactions where source amount differs materially from converted quantity multiplied by source rate. This is a diagnostic review table, not an automatic correction process. |
| `market_prices_daily`                 | `sql/03_market_measures.sql`                                             | Daily public market prices, market labels, variety, grade, units, and source.                                                                                                        |
| `market_arrivals_daily`               | `sql/03_market_measures.sql`                                             | Daily reported market arrivals and units.                                                                                                                                            |
| `weekly_arrivals_vs_prices`           | `sql/03_market_measures.sql`                                             | Weekly arrival totals alongside summaries of available daily modal prices.                                                                                                           |
| `transaction_market_price_comparison` | `sql/03_market_measures.sql`                                             | Transaction-level comparison against the same-date Erode RM modal-price benchmark, with an indicative status and limitations.                                                        |

The existing implementation uses `transactions_clean` as the principal cleaned transaction table. Logical entities such as farmers, buyers, markets, and calendar dimensions are documented in the target design but must not be represented as implemented database tables unless they are actually created and verified.

## 4. BRD Measure Definitions and SQL Mapping

| BRD measure                              | Definition and method                                                                                                                                                                        | SQL file                                                 | Result table                                   | Current status                                                                                                                                                                |
| ---------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------- | ---------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Clean transaction data                   | Standardize transaction dates, transaction types, quantities, units, rates, amounts, turmeric type, grade, and crop year.                                                                    | `sql/01_clean_transactions.sql`                          | `transactions_clean`                           | Built: 2,476 rows.                                                                                                                                                            |
| Average purchase price                   | Total purchase amount divided by total converted purchase quantity, grouped by month, turmeric type, and grade. The simple average of source rates is also retained.                         | `sql/02_financial_measures.sql`                          | `purchase_price_monthly`                       | Built: 246 groups.                                                                                                                                                            |
| Average sale price by buyer              | Total sale amount divided by total converted sale quantity, grouped by month, buyer code, turmeric type, and grade.                                                                          | `sql/02_financial_measures.sql`                          | `sale_price_by_buyer`                          | Built: 389 groups. Some buyer codes are missing.                                                                                                                              |
| Buyer payment delay                      | Calendar days between the sale transaction date and payment date.                                                                                                                            | `sql/02_financial_measures.sql`                          | `payment_delay`                                | Built: 510 sale records; 472 have payment dates and 38 are missing payment dates.                                                                                             |
| Monthly stock movement                   | Purchases minus sales, grouped by month, turmeric type, and crop year.                                                                                                                       | `sql/02_financial_measures.sql`                          | `monthly_stock_movements`                      | Built: 108 groups. Movement is not verified physical stock.                                                                                                                   |
| Opening and closing stock                | Opening inventory plus purchases minus sales, reconciled to actual stock records.                                                                                                            | Not implemented as a verified balance                    | Not available as a verified balance            | Not verifiable without confirmed opening balances and inventory reconciliation.                                                                                               |
| Daily Erode market prices                | Available daily minimum, maximum, and modal prices with date, market, variety, grade, unit, and source.                                                                                      | `sql/03_market_measures.sql`                             | `market_prices_daily`                          | Built: 314 rows; coverage is partial.                                                                                                                                         |
| Daily market arrivals                    | Available daily reported arrivals by market, commodity, date, quantity, and unit.                                                                                                            | `sql/03_market_measures.sql`                             | `market_arrivals_daily`                        | Built: 314 rows; coverage is partial.                                                                                                                                         |
| Weekly arrivals versus daily modal price | Weekly arrival totals and summaries of available daily modal prices.                                                                                                                         | `sql/03_market_measures.sql`                             | `weekly_arrivals_vs_prices`                    | Built: 100 groups.                                                                                                                                                            |
| Purchase price versus Erode benchmark    | Transaction purchase price compared with the same-date Erode RM modal price. Finger uses the modal price; bulb uses 88% of that price when a separate bulb price is unavailable.             | `sql/03_market_measures.sql`                             | `transaction_market_price_comparison`          | Indicative comparison; type and grade equivalence are not fully verified.                                                                                                     |
| Sale price versus Erode benchmark        | Transaction sale price compared with the same-date Erode RM modal-price benchmark, subject to type, price-unit, and grade limitations.                                                       | `sql/03_market_measures.sql`                             | `transaction_market_price_comparison`          | Indicative comparison; not a verified sale recommendation.                                                                                                                    |
| Transaction price gap                    | Transaction price per quintal minus the applicable benchmark price per quintal. Positive values indicate a transaction price above the benchmark; negative values indicate a price below it. | `sql/03_market_measures.sql`                             | `transaction_market_price_comparison`          | Built: 2,476 transaction rows; 434 have a calculated indicative price gap.                                                                                                    |
| Financial consistency diagnostic         | Compare `amount_source` with `quantity_qtl × rate_source`. Flag differences greater than the larger of ₹1 or 1% of the source amount.                                                        | `sql/02_financial_measures.sql`                          | `financial_consistency_review`                 | Built: 2,476 rows; 2,145 pass the diagnostic comparison and 331 are flagged for review. Passing is not proof of correctness; flagged records are not automatically corrected. |
| Purchase-to-sale margin                  | A valid margin requires sale proceeds to be linked to the corresponding purchase quantity or lot and the applicable costs.                                                                   | Not implemented as a verified measure                    | Not available as a verified margin table       | Not verified. Do not treat a difference between unrelated average purchase and sale prices as realized profit.                                                                |
| FIFO holding gain after costs            | Match sales to purchase inventory using FIFO within turmeric type, compare against the relevant market benchmark, and deduct applicable holding and polishing costs.                         | Not implemented as a verified calculation                | Not available as a verified holding-gain table | Blocked by unverified opening inventory, lot allocation, and cost basis.                                                                                                      |
| Old-crop stock                           | Report old-crop inventory separately using verified opening stock and transaction movements.                                                                                                 | Partially represented in `sql/02_financial_measures.sql` | `monthly_stock_movements`                      | Crop-year movements exist; actual old-crop stock balance is not verified.                                                                                                     |
| Data-quality reporting                   | Document invalid, incomplete, duplicate, test, and unmatched records, including their handling and counts.                                                                                   | Validation and loading workflows                         | Validation reports and loading reports         | Reports exist in the private project data; keep them traceable and do not publish private or personal data.                                                                   |

### Current Market Comparison Counts

The latest verified build reported the following counts for `transaction_market_price_comparison`:

| Check                                            |  Rows |
| ------------------------------------------------ | ----: |
| Total transaction rows                           | 2,476 |
| Rows with a calculated indicative price gap      |   434 |
| Rows without a same-date Erode price             | 1,629 |
| Rows with unknown turmeric type and no benchmark |   413 |
| Rows with multiple same-date Erode price records |     0 |

The 434 indicative comparisons consist of:

- Purchases: 346 rows — 231 finger and 115 bulb.
- Sales: 88 rows — 55 finger and 33 bulb.

The comparison uses same-date Erode RM modal prices. The benchmark does not establish that the transaction occurred at Erode. Agmarknet variety and grade labels have not been verified as equivalent to the transaction categories. Therefore, the results must be described as indicative, not fully grade-verified comparisons.

The status categories should not be treated as mutually exclusive unless the query explicitly defines them that way.

## 5. Market-Price Comparison Rules

### 5.1 Reference Price

1. Use the Erode RM modal price for the same transaction date when a valid record is available.
2. Use the modal price in rupees per quintal only when the source unit is compatible with the transaction unit.
3. For finger turmeric, use the Erode modal price as the reference.
4. For bulb turmeric, use a separately reported bulb modal price when it is available and verified.
5. If a separate bulb modal price is unavailable, the confirmed client rule permits an estimated bulb reference of 88% of the finger modal price.
6. Keep the estimated bulb price labelled as an estimate.
7. Do not assign a finger or bulb benchmark to transactions whose turmeric type is UNKNOWN.
8. Do not silently invent mappings between transaction-market names and Agmarknet market names.
9. A same-date Erode reference is a benchmark comparison, not proof of an exact transaction-market match.
10. Do not claim that polished/unpolished grade matching is verified when the source labels do not support that conclusion.

### 5.2 Price-Gap Interpretation

The implemented transaction price is calculated as:

`transaction price per quintal = transaction amount / converted quantity in quintals`

The indicative price gap is:

`price gap per quintal = transaction price per quintal - benchmark price per quintal`

- A positive gap means the transaction price is higher than the reference price.
- A negative gap means the transaction price is lower than the reference price.
- A missing gap means a required value or matching condition was unavailable or failed validation.
- A price gap alone is not a profit, margin, or holding-gain calculation.
- The same comparison table contains purchase and sale transactions. Reports must filter by transaction type when interpreting buying and selling results.

## 6. Financial Measures and Cost Assumptions

### Purchase Price

The weighted average purchase price is calculated as:

`total purchase amount / total converted purchase quantity`

The result is grouped by month, turmeric type, and grade. The simple average of source rates is retained separately and must not be confused with the weighted average.

### Sale Price

The weighted average sale price is calculated as:

`total sale amount / total converted sale quantity`

The result is grouped by month, buyer code, turmeric type, and grade.

### Payment Delay

Payment delay is calculated as:

`payment date - sale transaction date`

Missing payment dates remain missing. Payment dates before sale dates are flagged for review. They must not be silently interpreted as valid payment delays.

### Stock Movement

Net movement is calculated as:

`purchased quantity - sold quantity`

The current result is a transaction movement summary only. It does not establish the physical stock held at month-end.

### Financial Consistency Diagnostic

The `financial_consistency_review` table compares the recorded transaction amount with the amount implied by converted quantity and source rate:

`expected amount = quantity_qtl × rate_source`

`amount difference = amount_source - expected amount`

A record is flagged when the absolute difference is greater than the larger of ₹1 or 1% of the absolute source amount. The check also identifies invalid quantities and missing rate/amount values.

The latest verified build reported:

| Diagnostic result             |  Rows |
| ----------------------------- | ----: |
| Total transactions checked    | 2,476 |
| `PASS_DIAGNOSTIC_ONLY`        | 2,145 |
| `REVIEW_RATE_AMOUNT_MISMATCH` |   331 |

Interpretation and limitations:

- `PASS_DIAGNOSTIC_ONLY` means only that the record passed this particular arithmetic check. It does not prove that the recorded rate, amount, or quantity is correct.
- `REVIEW_RATE_AMOUNT_MISMATCH` identifies records requiring investigation; it does not prove which source field is incorrect.
- The diagnostic assumes that the source rate is expressed per quintal and the source amount represents the transaction total. That convention must be confirmed.
- Mixed rate scales, source-entry errors, unit conventions, or other causes may explain a mismatch; the diagnostic does not determine the cause.
- Source values and original CSV files are not automatically modified.
- Any correction must be supported by source evidence, documented, and reviewed before acceptance.

### Holding Gain and Costs

The client has specified a holding cost of ₹90 per quintal per month and a polishing cost of ₹150 per quintal once, subject to clarification of the applicable cost rules.

A verified FIFO holding-gain measure requires:

- A verified opening inventory balance.
- Purchase quantities and costs attributable to inventory lots.
- A reliable allocation of sales to purchase inventory.
- The applicable holding period.
- The polishing status and applicable polishing cost.
- A valid market benchmark for the relevant turmeric type and grade.
- Reconciliation of purchases, sales, and remaining stock.

Until these requirements are satisfied, FIFO holding gain and realized profit must be reported as unavailable, not as zero.

## 7. Data Quality and Reconciliation

### Transaction Loading

- Twelve monthly transaction files cover December 2025 through November 2026.
- The latest monthly-loading verification recorded 2,476 expected rows and 2,476 loaded rows.
- The loading workflow retains source identifiers and transaction status.
- Accepted unchanged records, corrected-and-accepted records, and set-aside records must remain distinguishable.
- Set-aside records must have documented reasons.
- Raw source files must remain unchanged.

### Validation

The validation process checks:

- Transaction identifiers and dates.
- Transaction type.
- Turmeric type, variety, and grade.
- Quantity, unit, rate, and amount.
- Crop year and payment date.
- Duplicate and test records.
- Missing party codes and other incomplete descriptive fields.
- Market data dates, prices, units, and source coverage.
- Arithmetic consistency between source amounts, source rates, and converted quantities.

The current clean transaction summary reports:

| Check                                           | Result |
| ----------------------------------------------- | -----: |
| Clean transaction rows                          |  2,476 |
| Missing transaction numbers                     |      0 |
| Missing transaction dates                       |      0 |
| Unrecognized transaction types requiring review |      0 |
| Missing converted quantities                    |      0 |
| Missing source rates                            |      0 |
| Missing source amounts                          |      0 |

These checks do not imply that all descriptive fields are complete or that all business measures are verified. In particular, the presence of source rates and amounts does not establish that those values are mutually consistent.

### Known Data-Quality Issues

- Party codes, village names, and market names include incomplete or inconsistent values.
- Crop-year values include records requiring review.
- Duplicate candidates and possible test rows are tracked separately.
- Payment dates are missing for some sale records.
- Agmarknet coverage does not span the complete transaction period.
- Transaction market labels do not provide verified exact matches to the Erode RM benchmark.
- Turmeric variety and grade equivalence between transaction data and Agmarknet is not verified.
- Unknown turmeric types remain unbenchmarked.
- Physical stock balances and lot-level inventory allocation have not been verified.
- The financial consistency diagnostic flags 331 of 2,476 records for source amount/rate review. These flags are not automatic corrections and require investigation against source evidence.

Detailed issue counts must be taken from the latest validation reports rather than copied from an older run.

## 8. Client Decisions and Assumptions

The following decisions were documented from client feedback received on 15 and 18 December 2026:

1. Standardize transaction descriptions such as Kharid and Purchase while retaining the original wording.
2. Map New crop to 2025-26 and Old crop to 2024-25.
3. Use the main CURCUMIN field as the priority and remarks only when the main field is blank.
4. Mark incomplete information as Unknown rather than inventing classifications.
5. Preserve the existing monthly stock and sales report format unless a documented reason justifies a change.
6. Use Erode modal prices for finger turmeric.
7. When a separate bulb modal price is unavailable, derive the bulb reference as 88% of the finger modal price.
8. Keep finger and bulb comparisons separate.
9. Preserve the original purchase-time polished/unpolished condition when later polishing occurs.
10. Record later polishing activity separately where the required data is available.
11. Use the December 2025 opening balance available in the records only after its source and value are verified.

### Implementation Note

The current cleaning SQL classifies records explicitly identified as mixed finger and bulb as UNKNOWN. This does not yet implement the documented client decision to classify all such mixed lots as bulb. The discrepancy must be reviewed before claiming full compliance with that decision.

The current market-price comparison uses the same-date Erode RM benchmark and the 88% bulb estimate. It does not yet establish an exact grade-specific market match. That limitation must remain visible in reports.

## 9. Items Requiring Clarification or Further Implementation

1. Confirm the approved bag-to-kilogram conversion.
2. Confirm the method for handling missing payment dates in summary reporting.
3. Confirm the polishing-cost application rule and the availability of polishing activity records.
4. Verify the source and value of the December 2025 opening stock balance.
5. Establish whether purchase lots can be reliably linked to subsequent sales.
6. Confirm whether a suitable grade crosswalk exists between transaction records and Agmarknet.
7. Implement and validate a separate purchase-to-sale margin table if the source data supports a defensible measure.
8. Implement verified FIFO inventory allocation before reporting holding gain.
9. Review mixed-lot classification to ensure that the confirmed client rule is implemented correctly.
10. Confirm market-data coverage requirements for Erode and Nizamabad across the full requested period.
11. Confirm that the transaction source rate is consistently expressed per quintal and that the source amount is the transaction total before treating the financial consistency diagnostic as a definitive business rule.

## 10. Build and Verification

Run the build from the project root:

`python src/build_duckdb.py`

The build executes:

1. `sql/01_clean_transactions.sql`
2. `sql/02_financial_measures.sql`
3. `sql/03_market_measures.sql`

The build verifies that the expected tables exist and contain rows. The expected-table list includes `financial_consistency_review`. The build also prints the clean transaction summary and measure availability table.

The latest successful build verified these result-table row counts:

| Table                                 |  Rows |
| ------------------------------------- | ----: |
| `transactions_clean`                  | 2,476 |
| `purchase_price_monthly`              |   246 |
| `sale_price_by_buyer`                 |   389 |
| `payment_delay`                       |   510 |
| `monthly_stock_movements`             |   108 |
| `measure_availability`                |     8 |
| `market_prices_daily`                 |   314 |
| `market_arrivals_daily`               |   314 |
| `weekly_arrivals_vs_prices`           |   100 |
| `transaction_market_price_comparison` | 2,476 |
| `financial_consistency_review`        | 2,476 |

A successful build confirms that the SQL executes and expected tables are populated. It does not independently prove that every column is non-empty, that every benchmark is valid, or that every BRD measure is fully implemented. Separate measure-level checks are required for missing values, calculation status, matching status, and source coverage.

## 11. Privacy and Publication

- Do not expose farmer names, mobile numbers, or other personal details in reports, dashboards, logs, or public GitHub files.
- Publish only documented, privacy-safe project artefacts.
- Keep raw transaction files, private manifests, and detailed sensitive review records out of the public repository.
- Preserve source data unchanged and make transformations reproducible.
- Do not fabricate missing prices, inventory balances, party identifiers, or profit measures.

## 12. Document Status

- **Project:** HarvestIQ – Phase 1
- **Client:** Bhavani Turmeric Traders
- **Document:** Design Document
- **Prepared / revised:** 1 January 2027
- **Status:** Revised Draft – Pending Client Approval
- **Approval date:** Pending
