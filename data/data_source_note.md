# Public Market Data Source Note

## 1. Data Source

- **Source:** Government of India – Open Government Data Platform
- **Website:** https://data.gov.in/
- **Dataset:** Variety-wise Daily Market Prices Data of Commodity
- **Department:** Department of Agriculture and Farmers Welfare
- **Granularity:** Daily
- **Download date:** 02 January 2027
- **Commodity:** Turmeric
- **Commodity code:** 39
- **Requested period:** 01 December 2025 to 30 November 2026

## 2. Markets and Downloaded Files

| State | District | Markets in downloaded data | Raw file | Records |
|---|---|---|---|---:|
| Tamil Nadu | Erode | Chithode APMC, Chithode RM, Erode APMC, Erode RM, Perundurai APMC, Perundurai RM, Thalavadi APMC | agmarknet_erode_turmeric.csv | 353 |
| Telangana | Nizamabad | Nizamabad APMC | agmarknet_nizamabad_turmeric.csv | 376 |

Both CSV files are preserved in `data/raw/`.

## 3. Actual Date Coverage

| District | First available date | Last available date | Records |
|---|---|---|---:|
| Erode | 25 March 2026 | 30 November 2026 | 353 |
| Nizamabad | 01 December 2025 | 30 November 2026 | 376 |

Erode has no returned records before 25 March 2026 within the requested period. This limitation is retained and reported rather than filling the gap with assumed prices.

## 4. Dates Without Records

A calendar-date comparison across the requested period identified:

- **Erode:** 204 calendar dates without records.
- **Nizamabad:** 172 calendar dates without records.

These counts include weekends and possible market holidays. They should not be interpreted as confirmed missing trading days.

## 5. Data Fields

The downloaded files contain:

- Arrival_Date
- Commodity
- Commodity_Code
- District
- Grade
- Market
- Max_Price
- Min_Price
- Modal_Price
- State
- Variety

Prices are recorded in the source dataset and should retain their original units and values during processing.

## 6. SHA-256 Checksums and Integrity Verification

SHA-256 checksums were calculated on the original downloaded files and recalculated after inspection.

| Raw file | SHA-256 |
|---|---|
| agmarknet_erode_turmeric.csv | `527909DDF84499A8E385BBD5FABF8218494504A737E9ED79A09E1C3083749238` |
| agmarknet_nizamabad_turmeric.csv | `5C52B6CDC3313A3687FE98A86893967AB096DC66F4722E4E52067673A365ABE7` |

Both recalculated hashes match the original hashes. This confirms that the original raw source files remained unchanged during the verification process.

## 7. Data Integrity and Limitations

Original downloaded files are retained separately in `data/raw/`. Cleaning and transformations should be performed on derived copies, without modifying the original source files.

The Erode dataset has incomplete coverage for the requested period. Dates without records are not automatically treated as missing trading days because weekends and market holidays may explain some gaps.

No unreported values have been filled or assumed.