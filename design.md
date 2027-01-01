# HarvestIQ – Design Document

## Data flow

- **Input files:** Twelve monthly turmeric transaction CSV files (December 2025 to November 2026), along with public daily turmeric price and arrivals data for Erode and Nizamabad.
- **Cleaning steps:** Preserve raw files unchanged; standardize dates, transaction types, varieties, grades, quantities and units; preserve original transaction descriptions separately; map New to 2025–26 and Old to 2024–25; classify mixed finger and bulb lots as bulb; use the main CURCUMIN column as the priority and remarks only when the main column is blank; preserve the original unpolished purchase status even if the turmeric is polished later; validate records; identify duplicates and invalid rows with reasons; mark incomplete details as Unknown.
- **Output tables:** Transactions, farmers, buyers, markets, calendar, and daily public market prices and arrivals.

## Database Tables

| Table Name          | Purpose and Important Fields                                                                                                                                                                                                                                  |
| ------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| transactions        | Stores cleaned purchase and sales records, including transaction date, type, variety, grade, quantity, unit, rate, amount, crop year and farmer/buyer codes. Original transaction descriptions and original purchase polishing status will also be preserved. |
| farmers             | Stores unique farmer codes for identifying purchase parties without exposing personal information.                                                                                                                                                            |
| buyers              | Stores unique buyer codes for identifying sales parties without exposing personal information.                                                                                                                                                                |
| markets             | Stores market identifiers and standardized market names such as Erode and Nizamabad.                                                                                                                                                                          |
| calendar            | Stores date, month, year and other calendar details for time-based analysis.                                                                                                                                                                                  |
| daily_market_prices | Stores daily minimum, maximum and modal prices, arrivals, market, commodity variety, **grade**, source and download date. The grade field supports grade-specific market price matching.                                                                      |

Raw transaction files will be preserved unchanged. Cleaned tables will be generated through documented and repeatable data-processing steps.

## Measures

1. Average purchase price per quintal by turmeric type, grade, and month.
2. Finger turmeric purchase prices must only be compared against finger turmeric market prices, and bulb turmeric purchase prices must only be compared against bulb turmeric market prices. Cross-grade comparisons are strictly prohibited. Each comparison must use its respective grade-specific modal price.
3. Average sale price per quintal by buyer and turmeric type.
4. Buyer payment delay in days, calculated from the sale date to payment date.
5. Weekly Erode market arrivals compared with daily modal prices.
6. Month-end stock quantity by turmeric type, including opening stock, purchases, sales, and closing stock.
7. Holding gain calculated by comparing the sale value with the corresponding Erode market price during the purchase month, after deducting applicable holding costs.
8. Separate reporting of old-crop stock.
9. Apply FIFO (First In, First Out) within each turmeric type for holding-period calculations.
10. Apply the specified holding cost of ₹90 per quintal per month and polishing cost of ₹150 per quintal once, subject to client clarification.
11. When separate Erode bulb prices are unavailable, calculate the bulb modal price as 88% of the finger modal price.
12. Include buying and selling price comparisons against Erode market prices to help the client evaluate whether to sell sooner or hold stock.

### Separate Finger and Bulb Price Comparisons

1. Finger turmeric purchases will be compared only with the Erode finger modal price.
2. Bulb turmeric purchases will be compared only with the Erode bulb modal price.
3. When Agmarknet does not provide a separate bulb modal price, calculate it as 88% of the Erode finger modal price.
4. Finger and bulb prices must never be compared against each other.
5. Mixed finger and bulb lots will be classified as bulb and compared using the bulb price.
6. All price comparisons will use the corresponding turmeric type and exact grade. Finger transactions will use finger prices, and bulb transactions will use bulb prices. A transaction must be matched only with the modal price for the same type and grade.
7. The same corresponding turmeric type and grade separation will be maintained in purchase and selling price comparisons.

## Data Quality Checks

1. Verify that all 12 monthly transaction files are loaded successfully.
2. Reconcile input row counts with processed records. Every row must be classified as accepted unchanged, corrected and accepted, or set aside with a reason.
3. Validate transaction dates, transaction types, varieties, grades, quantities, units and rates.
4. Identify exact duplicate records and invalid test rows. Record excluded rows with reasons.
5. Verify quantity conversions into quintals using the approved unit conversion rules.
6. Check missing values and document all corrections without modifying the original raw files.
7. Validate public market data for positive prices and ensure minimum price <= modal price <= maximum price.
8. Check that there is only one record per market, variety and trading date.
9. Record missing market-data dates and their sources. Do not silently fill missing values.
10. Ensure that all market prices use the correct unit of rupees per quintal and arrivals have documented units.
11. Stop the data-processing run when a mandatory validation check fails.
12. Ensure farmer names and mobile numbers are not exposed in reports, dashboards, logs or GitHub files.
13. Verify that finger transactions are compared only with finger prices and bulb transactions only with bulb prices, using the exact corresponding grade-specific modal price; flag cross-type or cross-grade matches.
14. Ensure that the original unpolished purchase status is retained even if the turmeric is polished later.

## Confirmed Client Decisions

The following decisions were confirmed by Karthikeyan S on 15 December 2026:

1. Mixed finger and bulb turmeric lots will be classified as bulb.
2. New crop will be mapped to 2025–26 and Old crop to 2024–25.
3. The main CURCUMIN column will take priority. Remarks will be used only when the main column is blank.
4. Different transaction descriptions such as Kharid and Purchase will be standardized under common categories while preserving the original wording separately.
5. Incomplete information about variety, grade or crop year will be marked as Unknown rather than classified through assumptions.
6. The existing monthly stock and sales report format will be retained unless there is a clear reason to change it. Any changes will be documented.
7. Erode modal price will be used for finger turmeric. If separate bulb prices are unavailable, bulb price will be calculated as 88% of the finger modal price.
8. The December 2025 opening stock will use the opening balance available in the records. This assumption will be recorded in the decision log.

The following additional decisions were confirmed through Karthikeyan S's feedback on 18 December 2026:

9. Finger and bulb turmeric must be compared separately using their corresponding market prices and grades. They must never be compared against each other's prices.
10. Mixed finger and bulb lots will be treated as bulb and compared using the bulb modal price.
11. When Agmarknet does not provide a separate bulb modal price, the bulb modal price will be calculated as 88% of the Erode finger modal price.
12. Unpolished purchases will retain their original unpolished status even if the turmeric is polished later. The later polishing activity will be recorded separately without changing the original purchase classification.

## Items Requiring Client Clarification

1. Confirm the method for calculating average purchase and sale prices, such as weighted average based on quantity or simple average of transaction rates.
2. Clarify the polishing cost rule, because the brief says polishing cost by lot is not recorded but also specifies ₹150 per quintal once.
3. Confirm how records with missing payment dates should be handled when calculating buyer payment delays.

## Document Status

- **Project:** HarvestIQ – Phase 1
- **Client:** Bhavani Turmeric Traders
- **Document:** Design Document
- **Prepared on:** 18 December 2026
- **Status:** Revised Draft – Pending Client Approval
- **Approval date:** Pending

## Data Processing Rules

1. Preserve the original purchase condition (Polished or Unpolished) as recorded at the time of purchase.
2. If a lot purchased as Unpolished is polished later, its original purchase condition must remain Unpolished. Do not overwrite or reclassify the original purchase condition.
3. Record every subsequent polishing activity separately from the original purchase record, including the activity date and the available lot reference/details.
4. Preserve the raw source data unchanged. Store the original purchase condition and subsequent polishing activity in distinct fields or records so that the purchase-time classification remains auditable.
5. For market-price matching, use the same turmeric type and exact grade as the transaction. Do not use a finger modal price for bulb transactions or a modal price belonging to a different grade.
6. When a separate bulb modal price is unavailable, derive the bulb modal price as 88% of the Erode finger modal price and label the derived value as an estimate.

## Table Construction

1. Load the original monthly transaction CSV files without modifying them.
2. Apply documented cleaning and standardization rules using Python and pandas.
3. Preserve original transaction descriptions separately from standardized categories.
4. Apply the confirmed client decisions for mixed lots, crop-year mapping and curcumin values.
5. Preserve the original unpolished purchase status even if the turmeric is polished later. Record subsequent polishing activity separately.
6. Validate the cleaned records before loading them into DuckDB.
7. Generate the transactions table from validated transaction records.
8. Generate farmers and buyers tables using unique party codes.
9. Generate markets and calendar tables using standardized market and date information.
10. Load public daily market prices and arrivals into the daily_market_prices table.
11. Store cleaned outputs in a reproducible format using DuckDB and Parquet.

## Row Reconciliation

Every input row will be accounted for in one of three final categories:

- Accepted unchanged: Valid records accepted without modification.
- Corrected and accepted: Records standardized using documented correction rules and accepted into the cleaned data.
- Set aside: Duplicate, test or invalid records excluded with a recorded reason.

The original raw files will remain unchanged, and input and output row counts will be reconciled.

## Public Market Data Sources

- **Primary source:** Agmarknet daily market reports for Erode and Nizamabad.
- **Secondary sources:** CEDA Agri Market Data and data.gov.in for cross-checking or filling documented gaps.
- Record the source, download date, market, variety, **grade**, price unit and arrivals unit. Store grade with each daily market-price record so that comparisons can be matched at the same grade.
- Use the Erode modal price as the finger modal price for finger turmeric.
- **Agmarknet bulb-price fallback note:** When Agmarknet does not provide a separate bulb modal price for the relevant market and trading date, use the Erode finger modal price as the reference finger price and calculate the bulb modal price as 88% of that finger modal price.
- The calculated bulb modal price is a derived estimate, not a separately reported Agmarknet bulb price. It will be clearly labelled as **Estimated bulb modal price (88% of finger modal price)** in analysis, comparisons and reports wherever this fallback is applied.
- When a separate bulb modal price is available from the selected source for the relevant market and date, use that reported bulb price instead of the 88% estimate.
- Finger and bulb transactions will be compared separately using their corresponding prices and grades. Finger transactions must use finger prices; bulb transactions must use bulb prices. They must never be compared against each other's prices.
- Mixed lots classified as bulb will use the bulb modal price.
- Missing market dates will be documented rather than silently filled.

## Decision Log

This is the separate decision log for confirmed client requirements and the processing assumptions used to implement them. Each entry records the decision, the assumption or rule applied, and its impact on data processing.

| No. | Date             | Client requirement / decision                                                                                                                                          | Assumption or rule applied                                                                                                     | Impact on data processing                                                                                                                                                                 |
| --- | ---------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | 18 December 2026 | Finger and bulb purchase prices must be compared only with their corresponding turmeric type and grade-specific market prices. Cross-grade comparisons are prohibited. | A valid price match requires the same turmeric type, grade, market and trading date.                                           | Add a **grade** field to `daily_market_prices`; match each transaction only to the modal price for its own type and grade. Flag mismatched comparisons.                                   |
| 2   | 18 December 2026 | Use the Erode finger modal price and derive a bulb modal price when Agmarknet does not provide a separate bulb modal price.                                            | The bulb modal price is estimated as 88% of the Erode finger modal price only when a separate bulb modal price is unavailable. | Calculate and label the derived value as **Estimated bulb modal price (88% of finger modal price)**. Use a separately reported bulb price when available.                                 |
| 3   | 18 December 2026 | Mixed finger and bulb lots must be classified as bulb.                                                                                                                 | The lower-grade classification applies to mixed lots.                                                                          | Standardize mixed lots to bulb and use the corresponding bulb, grade-specific modal price for comparisons.                                                                                |
| 4   | 18 December 2026 | New crop must map to 2025–26 and Old crop to 2024–25.                                                                                                                  | These crop-year mappings are fixed client-approved mappings.                                                                   | Standardize crop-year values during cleaning; do not infer a different crop year from incomplete information.                                                                             |
| 5   | 18 December 2026 | The main CURCUMIN column takes priority; remarks are used only when the main column is blank.                                                                          | Remarks are a fallback source, not an alternative when the main column contains a value.                                       | Read the main CURCUMIN column first and consult remarks only for blank main-column values; preserve source values for traceability.                                                       |
| 6   | 18 December 2026 | Preserve the original purchase condition (Polished or Unpolished), even if the lot is polished later. Record later polishing separately.                               | Purchase condition describes the lot at purchase time and must not be changed by later processing activity.                    | Retain the purchase-time condition in the original transaction record and store subsequent polishing activity separately without overwriting the original condition.                      |
| 7   | 18 December 2026 | All client decisions, assumptions and processing impacts must be explicitly documented in a separate Decision Log.                                                     | The log is the traceable record of the rules used to clean, classify, match and analyse the data.                              | Maintain this section as a separate project record and update it whenever the client confirms or changes a rule; link each decision to the relevant processing rule and validation check. |

### Earlier Client Decisions Retained in the Log

| Date             | Decision / Assumption                                                                                  | Processing impact                                                                                             |
| ---------------- | ------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------- |
| 15 December 2026 | Use the December 2025 opening balance available in the records.                                        | Use that balance as December 2025 opening stock and document its source; do not substitute an inferred value. |
| 15 December 2026 | Standardize transaction descriptions while preserving their original wording.                          | Store the standardized category separately from the original transaction description.                         |
| 15 December 2026 | Incomplete variety, grade or crop-year details are marked as Unknown.                                  | Do not infer missing details; flag Unknown values and avoid unsupported classifications.                      |
| 15 December 2026 | Retain the existing monthly stock and sales report format unless there is a clear reason to change it. | Preserve the current report structure by default and document any justified changes.                          |

## Project Risks

1. Missing or inconsistent transaction details may affect classification and analysis.
2. Separate bulb market prices may not be available for every trading date.
3. Missing payment dates may affect buyer payment-delay calculations.
4. Unclear polishing-cost information may affect holding-gain calculations.
5. Missing public market data may limit daily price comparisons.
6. Inconsistent source records may require documented corrections and client review.
7. Incorrect separation of finger and bulb prices may lead to inaccurate market comparisons. This will be prevented through separate price comparison rules and validation checks.

## BRD Measure Definitions, SQL Mapping, and Availability

### Build command

Run `python .\src\build_duckdb.py` from the project root. The script executes the documented SQL files in order and verifies that the expected result tables exist and contain rows.

### Measure definitions

| BRD measure | Definition | SQL file | Result table | Current status |
|---|---|---|---|---|
| Clean transaction data | Parse and standardize transaction dates, categories, quantities, rates, and amounts | `sql/01_clean_transactions.sql` | `transactions_clean` | Built: 2,476 rows |
| Average purchase price | Total purchase amount divided by total converted quantity, grouped by month, turmeric type, and grade; simple average of source rates also retained | `sql/02_financial_measures.sql` | `purchase_price_monthly` | Built: 246 groups |
| Average sale price by buyer | Total sale amount divided by total converted quantity, grouped by month, buyer code, turmeric type, and grade | `sql/02_financial_measures.sql` | `sale_price_by_buyer` | Built: 389 groups |
| Buyer payment delay | Calendar days between sale transaction date and payment date | `sql/02_financial_measures.sql` | `payment_delay` | 510 sale records; missing and invalid dates require review |
| Monthly stock movement | Purchases less sales by month, turmeric type, and crop year | `sql/02_financial_measures.sql` | `monthly_stock_movements` | Built: 108 groups; movements are not actual inventory balances |
| Opening and closing stock | Opening balance plus purchases less sales, reconciled to verified stock records | `sql/02_financial_measures.sql` | `monthly_stock_movements` | Not verifiable until opening balances and inventory reconciliation are supplied |
| Daily Erode market prices | Available daily minimum, maximum, and modal prices with market, variety, grade, date, unit, and source | `sql/03_market_measures.sql` | `market_prices_daily` | 314 rows; partial date coverage |
| Daily Erode arrivals | Daily reported arrivals by market, commodity, date, quantity, and unit | `sql/03_market_measures.sql` | `market_arrivals_daily` | 314 rows; partial date coverage |
| Weekly arrivals versus daily modal price | Sum reported arrivals and summarize available daily modal prices by market and week | `sql/03_market_measures.sql` | `weekly_arrivals_vs_prices` | 100 groups; coverage depends on available source records |
| Transaction-to-market price gap | Transaction price minus the verified modal price for the same date, market, turmeric type, and grade | `sql/03_market_measures.sql` | `transaction_market_price_comparison` | Status table built; verified price gaps not yet calculated |
| FIFO holding gain after costs | Sale proceeds compared with matched purchase-lot cost and market benchmark, less applicable holding and polishing costs | Not yet implemented as a verified calculation | Not yet available | Blocked by missing verified lot allocation, opening inventory, and cost basis |

### Data limitations and assumptions

- The source transaction files cover December 2025 through November 2026. Available Erode Agmarknet data begins on 25 March 2026, so market comparisons cannot cover the full transaction period.
- Agmarknet variety and grade labels have not been verified as equivalent to the transaction turmeric types and grades. A verified crosswalk is required before calculating price gaps.
- Do not infer a bulb modal price from 88% of finger modal price until the applicable client rule and matching conditions are implemented and verified.
- The conversion of one bag to 70 kg is a working assumption and requires confirmation.
- Crop-year mappings for `Old` and `New` are provisional. Numeric crop-year labels and missing values require clarification.
- Missing payment dates and payment dates preceding sale dates must be reported explicitly rather than silently treated as valid delays.
- Monthly purchase and sale movements do not establish physical stock balances without a verified opening balance and reconciliation.
- FIFO holding gains must not be reported as calculated until purchase lots, inventory allocation, applicable costs, and market benchmarks can be verified.

### Result-table validation

The build script verifies that expected tables exist and contain rows. This does not prove that every measure is complete or that every result column is populated. Measure-specific checks must also examine missing values, invalid dates, matching status, units, and source coverage.

Raw transaction and market source files must remain unchanged. Documented transformations belong in SQL; unresolved values and assumptions must remain visible in the results.
