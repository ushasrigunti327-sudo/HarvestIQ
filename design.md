# HarvestIQ – Design Document

## Data flow

- **Input files:** Twelve monthly turmeric transaction CSV files (December 2025 to November 2026), along with public daily turmeric price and arrivals data for Erode and Nizamabad.
- **Cleaning steps:** Preserve raw files unchanged; standardize dates, transaction types, varieties, grades, quantities and units; validate records; identify duplicates and invalid rows with reasons.
- **Output tables:** Transactions, farmers, buyers, markets, calendar, and daily public market prices and arrivals.

## Database Tables

| Table Name          | Purpose and Important Fields                                                                                                                                 |
| ------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| transactions        | Stores cleaned purchase and sales records, including transaction date, type, variety, grade, quantity, unit, rate, amount, crop year and farmer/buyer codes. |
| farmers             | Stores unique farmer codes for identifying purchase parties without exposing personal information.                                                           |
| buyers              | Stores unique buyer codes for identifying sales parties without exposing personal information.                                                               |
| markets             | Stores market identifiers and standardized market names such as Erode and Nizamabad.                                                                         |
| calendar            | Stores date, month, year and other calendar details for time-based analysis.                                                                                 |
| daily_market_prices | Stores daily minimum, maximum and modal prices, arrivals, market, commodity variety, source and download date.                                               |

Raw transaction files will be preserved unchanged. Cleaned tables will be generated through documented and repeatable data-processing steps.

## Measures

1. Average purchase price per quintal by turmeric type, grade, and month.
2. Compare each purchase transaction's price per quintal with the Erode daily modal market price for the same trading date and corresponding turmeric type, wherever available.
3. Average sale price per quintal by buyer and turmeric type.
4. Buyer payment delay in days, calculated from the sale date to payment date.
5. Weekly Erode market arrivals compared with daily modal prices.
6. Month-end stock quantity by turmeric type, including opening stock, purchases, sales, and closing stock.
7. Holding gain calculated by comparing the sale value with the Erode market price during the purchase month, after deducting applicable holding costs.
8. Separate reporting of old-crop stock.
9. Apply FIFO (First In, First Out) within each turmeric type for holding-period calculations.
10. Apply the specified holding cost of ₹90 per quintal per month and polishing cost of ₹150 per quintal once, subject to client clarification.

## Data Quality Checks

1. Verify that all 12 monthly transaction files are loaded successfully.
2. Reconcile input row counts with processed records. Every row must be classified as loaded, corrected, or set aside with a reason.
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

## Items Requiring Client Clarification

1. Confirm how mixed finger and bulb turmeric lots should be classified.
2. Confirm how crop-year values such as New and Old should be mapped.
3. Confirm which curcumin value should be used when it appears in both the CURCUMIN column and remarks.
4. Confirm the method for calculating average purchase and sale prices.
5. Clarify the polishing cost rule, because the brief says polishing cost by lot is not recorded but also specifies ₹150 per quintal once.
6. Confirm how missing or unknown transaction details should be handled.
7. Confirm whether separate Erode market prices are available for finger and bulb turmeric.
## Document Status

- **Project:** HarvestIQ – Phase 1
- **Client:** Bhavani Turmeric Traders
- **Document:** Design Document
- **Prepared on:** 18 December 2026
- **Status:** Draft – Pending Client Approval
- **Approval date:** Pending
## Table Construction

1. Load the original monthly transaction CSV files without modifying them.
2. Apply documented cleaning and standardization rules using Python and pandas.
3. Validate the cleaned records before loading them into DuckDB.
4. Generate the transactions table from validated transaction records.
5. Generate farmers and buyers tables using unique party codes.
6. Generate markets and calendar tables using standardized market and date information.
7. Load public daily market prices and arrivals into the daily_market_prices table.
8. Store cleaned outputs in a reproducible format using DuckDB and Parquet.

## Row Reconciliation

Every input row will be accounted for in one of three categories:

- Loaded: Valid records accepted into the cleaned data.
- Corrected: Records standardized using documented correction rules.
- Set aside: Duplicate, test or invalid records excluded with a recorded reason.

The original raw files will remain unchanged, and input and output row counts will be reconciled.

## Public Market Data Sources

- Primary source: Agmarknet daily market reports for Erode and Nizamabad.
- Secondary sources: CEDA Agri Market Data and data.gov.in for cross-checking or filling documented gaps.
- Record the source, download date, market, variety, price unit and arrivals unit.
- Missing market dates will be documented rather than silently filled.

## Project Risks

1. Missing or inconsistent transaction details may affect classification and analysis.
2. Separate bulb market prices may not be available for every trading date.
3. Inconsistent crop-year and variety descriptions may require client clarification.
4. Missing payment dates may affect buyer payment-delay calculations.
5. Unclear polishing-cost information may affect holding-gain calculations.
6. Missing public market data may limit daily price comparisons.