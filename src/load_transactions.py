
from pathlib import Path
import hashlib
import csv
import json
import subprocess
import sys

import duckdb
import pandas as pd


# Project paths
ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PRIVATE_DIR = ROOT / "data" / "private"
MANIFEST_PATH = PRIVATE_DIR / "baseline_manifest.csv"
DB_PATH = PRIVATE_DIR / "harvestiq.duckdb"
LOG_PATH = PRIVATE_DIR / "load_log.csv"

EXPECTED_FILES = 12


def sha256_file(path: Path) -> str:
    """Calculate a file's SHA-256 checksum."""
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def count_csv_rows(path: Path) -> int:
    """Count CSV data rows, excluding the header."""
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        return max(sum(1 for _ in csv.reader(file)) - 1, 0)


def main() -> None:
    PRIVATE_DIR.mkdir(parents=True, exist_ok=True)

    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(
            f"Baseline manifest not found: {MANIFEST_PATH}"
        )

    manifest = pd.read_csv(MANIFEST_PATH, dtype={"File": str})
    files = sorted(RAW_DIR.glob("*.csv"))

    if len(files) != EXPECTED_FILES:
        raise RuntimeError(
            f"Expected {EXPECTED_FILES} monthly CSV files, "
            f"found {len(files)}."
        )

    expected_names = set(manifest["File"])
    actual_names = {file.name for file in files}

    if expected_names != actual_names:
        raise RuntimeError(
            "CSV filenames do not match the baseline manifest."
        )

    # Verify the original files before loading.
    for file in files:
        expected = manifest.loc[
            manifest["File"] == file.name
        ].iloc[0]

        actual_hash = sha256_file(file)
        actual_rows = count_csv_rows(file)

        if actual_hash.upper() != str(expected["SHA256"]).upper():
            raise RuntimeError(
                f"Checksum mismatch before loading: {file.name}"
            )

        if actual_rows != int(expected["DataRows"]):
            raise RuntimeError(
                f"Row-count mismatch before loading: {file.name}"
            )

    print("Running transaction validation before loading...")

    validator = ROOT / "src" / "validate_transactions.py"

    subprocess.run(
        [sys.executable, str(validator)],
        cwd=ROOT,
        check=True,
    )

    con = duckdb.connect(str(DB_PATH))
    log_records = []

    try:
        con.execute("""
            CREATE TABLE IF NOT EXISTS raw_transactions (
                source_file VARCHAR,
                source_row_number BIGINT,
                source_row_json VARCHAR
            )
        """)

        # Ensure the status column exists.
        con.execute("""
            ALTER TABLE raw_transactions
            ADD COLUMN IF NOT EXISTS status VARCHAR DEFAULT ''
        """)

        # Preserve existing status labels before reloading.
        existing_status = {
            (source_file, int(row_number)): status
            for source_file, row_number, status in con.execute("""
                SELECT source_file, source_row_number, status
                FROM raw_transactions
                WHERE status IS NOT NULL
                  AND TRIM(status) <> ''
            """).fetchall()
        }

        # Avoid duplicating rows when rerunning the loader.
        con.execute("DELETE FROM raw_transactions")

        for file in files:
            data = pd.read_csv(
                file,
                dtype=str,
                keep_default_na=False,
            )

            records = [
                (
                    file.name,
                    row_number,
                    json.dumps(
                        row,
                        ensure_ascii=False,
                    ),
                    existing_status.get(
                        (file.name, row_number),
                        "",
                    ),
                )
                for row_number, row in enumerate(
                    data.to_dict(orient="records"),
                    start=1,
                )
            ]

            if records:
                con.executemany(
                    """
                    INSERT INTO raw_transactions (
                        source_file,
                        source_row_number,
                        source_row_json,
                        status
                    )
                    VALUES (?, ?, ?, ?)
                    """,
                    records,
                )

            loaded_count = con.execute(
                """
                SELECT COUNT(*)
                FROM raw_transactions
                WHERE source_file = ?
                """,
                [file.name],
            ).fetchone()[0]

            expected = manifest.loc[
                manifest["File"] == file.name
            ].iloc[0]

            expected_count = int(expected["DataRows"])

            if loaded_count != expected_count:
                raise RuntimeError(
                    f"Loaded {loaded_count} rows from {file.name}; "
                    f"expected {expected_count}."
                )

            log_records.append({
                "File": file.name,
                "SourceRows": expected_count,
                "LoadedRows": loaded_count,
                "SetAsideRows": 0,
                "Difference": expected_count - loaded_count,
                "Status": "Loaded; row count reconciled",
                "SHA256": sha256_file(file),
            })

        total_loaded = con.execute(
            "SELECT COUNT(*) FROM raw_transactions"
        ).fetchone()[0]

        expected_total = int(manifest["DataRows"].sum())

        if total_loaded != expected_total:
            raise RuntimeError(
                f"Total loaded rows: {total_loaded}; "
                f"expected: {expected_total}."
            )

        # Verify raw files are unchanged after loading.
        for file in files:
            expected = manifest.loc[
                manifest["File"] == file.name
            ].iloc[0]

            if sha256_file(file).upper() != str(
                expected["SHA256"]
            ).upper():
                raise RuntimeError(
                    f"Checksum changed during loading: {file.name}"
                )

        pd.DataFrame(log_records).to_csv(
            LOG_PATH,
            index=False,
        )

        # Report final status counts.
        status_counts = con.execute("""
            SELECT
                CASE
                    WHEN status IS NULL OR TRIM(status) = ''
                    THEN '(blank)'
                    ELSE status
                END AS status,
                COUNT(*) AS row_count
            FROM raw_transactions
            GROUP BY 1
            ORDER BY 1
        """).fetchdf()

        print(f"Files loaded: {len(files)}")
        print(f"Expected rows: {expected_total}")
        print(f"Loaded rows:   {total_loaded}")
        print(f"Difference:    {expected_total - total_loaded}")
        print(f"Database:      {DB_PATH}")
        print(f"Load log:      {LOG_PATH}")
        print("\nRows by status:")
        print(status_counts.to_string(index=False))
        print("\nAll source checksums verified.")

    finally:
        con.close()


if __name__ == "__main__":
    main()
