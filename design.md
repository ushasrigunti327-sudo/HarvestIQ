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
| daily_market_prices | Stores daily minimum, maximum and modal prices, arrivals, market, commodity variety, source and download date.                                                                                                                                                |

Raw transaction files will be preserved unchanged. Cleaned tables will be generated through documented and repeatable data-processing steps.

## Measures

1. Average purchase price per quintal by turmeric type, grade, and month.
2. Compare each purchase transaction's price per quintal with the Erode daily modal market price for the same trading date and corresponding turmeric type and grade, wherever available.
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
6. All price comparisons will use the corresponding turmeric type and grade. Finger transactions will use finger prices, and bulb transactions will use bulb prices.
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
13. Verify that finger transactions are compared only with finger prices and bulb transactions only with bulb prices.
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

- Primary source: Agmarknet daily market reports for Erode and Nizamabad.
- Secondary sources: CEDA Agri Market Data and data.gov.in for cross-checking or filling documented gaps.
- Record the source, download date, market, variety, price unit and arrivals unit.
- Use Erode modal prices for finger turmeric.
- When separate bulb prices are unavailable, use 88% of the finger modal price for bulb turmeric, as confirmed by the client.
- Finger and bulb transactions will be compared separately using their corresponding prices and grades.
- Mixed lots classified as bulb will use the bulb modal price.
- Missing market dates will be documented rather than silently filled.

## Decision Log

The following assumptions and decisions will be recorded for future reference:

| Date             | Decision / Assumption                                                                                                             | Source              |
| ---------------- | --------------------------------------------------------------------------------------------------------------------------------- | ------------------- |
| 15 December 2026 | Mixed finger and bulb lots are classified as bulb.                                                                                | Client confirmation |
| 15 December 2026 | New = 2025–26 and Old = 2024–25.                                                                                                  | Client confirmation |
| 15 December 2026 | Main CURCUMIN column takes priority; remarks are used only when the main column is blank.                                         | Client confirmation |
| 15 December 2026 | Standardize transaction descriptions while preserving original wording.                                                           | Client confirmation |
| 15 December 2026 | Incomplete variety, grade or crop year details are marked as Unknown.                                                             | Client confirmation |
| 15 December 2026 | Retain the existing monthly stock and sales report format unless a clear reason for change exists.                                | Client confirmation |
| 15 December 2026 | Use Erode modal price for finger and 88% of finger modal price for bulb when separate bulb prices are unavailable.                | Client confirmation |
| 15 December 2026 | Use the December 2025 opening balance available in the records.                                                                   | Client confirmation |
| 18 December 2026 | Compare finger and bulb separately using their corresponding prices and grades. Never compare one type against the other's price. | Client feedback     |
| 18 December 2026 | Mixed lots classified as bulb must use the bulb modal price.                                                                      | Client feedback     |
| 18 December 2026 | Preserve unpolished purchase status even if the turmeric is polished later; record polishing separately.                          | Client feedback     |

## Project Risks

1. Missing or inconsistent transaction details may affect classification and analysis.
2. Separate bulb market prices may not be available for every trading date.
3. Missing payment dates may affect buyer payment-delay calculations.
4. Unclear polishing-cost information may affect holding-gain calculations.
5. Missing public market data may limit daily price comparisons.
6. Inconsistent source records may require documented corrections and client review.
7. Incorrect separation of finger and bulb prices may lead to inaccurate market comparisons. This will be prevented through separate price comparison rules and validation checks.
