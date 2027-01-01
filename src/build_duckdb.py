from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "private" / "harvestiq.duckdb"

SQL_FILES = [
    ROOT / "sql" / "01_clean_transactions.sql",
    ROOT / "sql" / "02_financial_measures.sql",
    ROOT / "sql" / "03_market_measures.sql",
]

EXPECTED_TABLES = [
    "transactions_clean",
    "purchase_price_monthly",
    "sale_price_by_buyer",
    "payment_delay",
    "monthly_stock_movements",
    "measure_availability",
    "market_prices_daily",
    "market_arrivals_daily",
    "weekly_arrivals_vs_prices",
    "transaction_market_price_comparison",
    "financial_consistency_review",
]

def main():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found: {DB_PATH}\n"
            "Run the monthly loading step first."
        )

    for sql_path in SQL_FILES:
        if not sql_path.exists():
            raise FileNotFoundError(f"SQL file not found: {sql_path}")

    with duckdb.connect(str(DB_PATH)) as con:
        for sql_path in SQL_FILES:
            print(f"\nRunning: {sql_path.name}")
            sql = sql_path.read_text(encoding="utf-8-sig")
            con.execute(sql)
            print(f"SUCCESS: {sql_path.name}")

        print("\nTABLE ROW-COUNT VERIFICATION")
        all_passed = True

        for table_name in EXPECTED_TABLES:
            table_exists = con.execute(
                """
                SELECT COUNT(*)
                FROM information_schema.tables
                WHERE table_schema = 'main'
                  AND table_name = ?
                """,
                [table_name],
            ).fetchone()[0]

            if not table_exists:
                print(f"FAIL: {table_name} was not created")
                all_passed = False
                continue

            row_count = con.execute(
                f'SELECT COUNT(*) FROM "{table_name}"'
            ).fetchone()[0]

            print(f"{table_name}: {row_count} rows")

            if row_count == 0:
                print(f"WARNING: {table_name} is empty")
                all_passed = False

        clean_summary = con.execute(
            """
            SELECT
                COUNT(*) AS row_count,
                COUNT(*) FILTER (WHERE txn_no IS NULL) AS missing_txn_no,
                COUNT(*) FILTER (WHERE txn_date IS NULL) AS missing_txn_date,
                COUNT(*) FILTER (WHERE txn_type = 'REVIEW') AS review_types,
                COUNT(*) FILTER (WHERE quantity_qtl IS NULL) AS missing_quantity_qtl,
                COUNT(*) FILTER (WHERE rate_source IS NULL) AS missing_rate,
                COUNT(*) FILTER (WHERE amount_source IS NULL) AS missing_amount
            FROM transactions_clean
            """
        ).fetchdf()

        print("\nCLEAN TRANSACTION SUMMARY")
        print(clean_summary.to_string(index=False))

        print("\nMEASURE AVAILABILITY")
        print(
            con.execute(
                """
                SELECT measure_name, status, result_table_or_reason
                FROM measure_availability
                ORDER BY measure_name
                """
            ).fetchdf().to_string(index=False)
        )

        if all_passed:
            print("\nBUILD SUCCEEDED: all expected tables exist and contain rows.")
        else:
            raise RuntimeError(
                "Build completed, but one or more expected tables are missing "
                "or empty. Review the output above."
            )


if __name__ == "__main__":
    main()