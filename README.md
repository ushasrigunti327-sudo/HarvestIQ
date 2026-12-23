# HarvestIQ Phase 1: Data Foundation and Market Analytics

## Project Overview
This project analyzes turmeric market data for Bhavani Turmeric Traders.

## Technology Stack
- Python 3.11+
- DuckDB
- pandas
- Pandera

## Setup
Install dependencies using: python -m pip install -r requirements.txt

## Project Status

### Completed
- Set up the Python development environment.
- Loaded all 12 monthly transaction files into DuckDB.
- Reconciled 2,476 source rows with 2,476 loaded rows.
- Verified monthly row counts and SHA-256 checksums.
- Created transaction validation and loading scripts.
- Published the monthly loading verification report.

### Next Steps
- Review and classify transaction data quality issues.
- Investigate duplicate candidates and transaction conflicts.
- Confirm business rules before applying data corrections.
