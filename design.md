# HarvestIQ – Design Document

## Data flow

- **Input files:** Twelve monthly turmeric transaction CSV files (December 2025 to November 2026), along with public daily turmeric price and arrivals data for Erode and Nizamabad.
- **Cleaning steps:** Preserve raw files unchanged; standardize dates, transaction types, varieties, grades, quantities and units; preserve original transaction descriptions separately; map New to 2025–26 and Old to 2024–25; classify mixed finger and bulb lots as bulb; use the main CURCUMIN column as the priority and remarks only when the main column is blank; preserve the original unpolished purchase status even if the turmeric is polished later; validate records; identify duplicates and invalid rows with reasons; mark incomplete details as Unknown.
- **Output tables:** Transactions, farmers, buyers, markets, calendar, and daily public market prices and arrivals.

## Quantity Standardisation

**Standard Unit: Quintal (Qtl)**

All quantity values in the cleaned transaction dataset will be standardised to quintals.

1 quintal = 100 kg.

The following conversion rules will be applied:

| Original Unit | Conversion Rule | Standard Unit |
|---|---|---|
| Qtl | No conversion | Qtl |
| Kg | Quantity / 100 | Qtl |
| Bags | Quantity × 70 / 100 | Qtl |

A standard bag is assumed to weigh 70 kg unless otherwise specified in the source records.

Original raw files will remain unchanged. Original quantity and unit values will be retained for traceability, while cleaned quantity values will consistently use Qtl.

Missing or unrecognised units will be flagged for review and will not be converted using unsupported assumptions.

## Farmer Identifier Anonymisation and Data Privacy

Farmer names and personal identifiers will be replaced with unique codes such as F001, F002 and F003 in all cleaned datasets.

- Each farmer will receive one consistent identifier across all twelve monthly files.
- Farmer names, phone numbers and addresses will not appear in cleaned tables, dashboard outputs, reports, logs, screenshots or repository files.
- Buyer identifiers will also be represented using codes in the clean tables.
- Any private identity mapping required for internal processing will be kept outside version control and will not be included in project outputs.
- Raw client files will remain unchanged and excluded from Git version control.
- Logs will contain only processing information, row counts, validation results and error summaries without personal information.

Automated validation and privacy checks will be performed to verify quantity standardisation, identifier consistency and the absence of personal data in generated outputs.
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
