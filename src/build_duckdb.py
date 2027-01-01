from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "private" / "harvestiq.duckdb"
SQL_PATH = ROOT / "sql" / "01_clean_transactions.sql"

def main():
    sql = SQL_PATH.read_text(encoding="utf-8-sig")

    with duckdb.connect(str(DB_PATH)) as con:
        con.execute(sql)

        result = con.execute("""
            SELECT
                COUNT(*) AS row_count,
                COUNT(*) FILTER (WHERE txn_no IS NULL) AS missing_txn_no,
                COUNT(*) FILTER (WHERE txn_date IS NULL) AS missing_txn_date,
                COUNT(*) FILTER (WHERE txn_type = 'REVIEW') AS review_types,
                COUNT(*) FILTER (WHERE quantity_qtl IS NULL) AS missing_quantity_qtl,
                COUNT(*) FILTER (WHERE rate_source IS NULL) AS missing_rate,
                COUNT(*) FILTER (WHERE amount_source IS NULL) AS missing_amount
            FROM transactions_clean
        """).fetchdf()

        print("CLEAN TABLE BUILD SUCCEEDED")
        print(result.to_string(index=False))
        print("\nOutput columns:")
        print(con.execute("DESCRIBE transactions_clean").fetchdf().to_string(index=False))

if __name__ == "__main__":
    main()
