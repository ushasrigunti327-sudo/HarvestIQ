from pathlib import Path
import csv
import re
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PRIVATE_DIR = ROOT / "data" / "private"
RULES_PATH = ROOT / "validation_rules.csv"

EXPECTED_FILES = 12

REQUIRED_COLUMNS = [
    "TXN_NO", "TXN_DATE", "TYPE", "PARTY_CODE",
    "PARTY_NAME", "MOBILE", "VILLAGE", "VARIETY",
    "GRADE", "QTY", "UNIT", "RATE", "AMOUNT",
    "MARKET", "PAY_DATE", "REMARKS", "CROP_YEAR",
    "CURCUMIN",
]

DATE_FORMATS = [
    "%d-%m-%Y", "%d-%b-%y", "%Y-%m-%d",
    "%d/%m/%y", "%d-%m-%y", "%d/%m/%Y",
]


def is_blank(series):
    return series.fillna("").astype(str).str.strip().eq("")


def main():
    if not RULES_PATH.exists():
        raise SystemExit("STOP: validation_rules.csv was not found.")

    with RULES_PATH.open(
        "r", newline="", encoding="utf-8-sig"
    ) as f:
        rules = list(csv.DictReader(f))

    rule_columns = [r["column"] for r in rules]

    if len(rule_columns) != len(REQUIRED_COLUMNS):
        raise SystemExit("STOP: rules file must contain 18 column rules.")

    if set(rule_columns) != set(REQUIRED_COLUMNS):
        raise SystemExit("STOP: rules file columns do not match source columns.")

    files = sorted(RAW_DIR.glob("*.csv"))

    if len(files) != EXPECTED_FILES:
        raise SystemExit(
            f"STOP: expected {EXPECTED_FILES} CSV files; found {len(files)}."
        )

    frames = []

    for file in files:
        df = pd.read_csv(file, dtype=str, keep_default_na=False)

        if list(df.columns) != REQUIRED_COLUMNS:
            raise SystemExit(
                f"STOP: column names/order do not match in {file.name}."
            )

        df["_source_file"] = file.name
        df["_source_row"] = range(2, len(df) + 2)
        frames.append(df)

    data = pd.concat(frames, ignore_index=True)
    issues = []

    def add_issue(mask, check, reason):
        mask = pd.Series(mask, index=data.index).fillna(False).astype(bool)

        for idx in data.index[mask]:
            issues.append({
                "source_file": data.at[idx, "_source_file"],
                "source_row": data.at[idx, "_source_row"],
                "transaction_code": data.at[idx, "TXN_NO"],
                "check": check,
                "reason": reason,
            })

    # Required text fields
    for col in ["TXN_NO", "PARTY_CODE", "PARTY_NAME",
                "VILLAGE", "MARKET"]:
        add_issue(
            is_blank(data[col]),
            col,
            f"Blank {col}; review required",
        )

    # Transaction and payment dates
    def parse_dates(series):
        text = series.astype(str).str.strip()
        result = pd.Series(pd.NaT, index=series.index)

        for fmt in DATE_FORMATS:
            parsed = pd.to_datetime(text, format=fmt, errors="coerce")
            result = result.fillna(parsed)

        return result, text.eq("")

    txn_dates, txn_blank = parse_dates(data["TXN_DATE"])
    add_issue(txn_blank, "TXN_DATE", "Missing transaction date")
    add_issue(
        ~txn_blank & txn_dates.isna(),
        "TXN_DATE",
        "Unrecognized transaction date format",
    )

    pay_dates, pay_blank = parse_dates(data["PAY_DATE"])
    add_issue(
        ~pay_blank & pay_dates.isna(),
        "PAY_DATE",
        "Unrecognized payment date format",
    )

    # Known transaction types
    known_types = {"PUR", "PURCHASE", "KHARID", "SALE", "DESP"}
    normalized_types = data["TYPE"].str.strip().str.upper()
    add_issue(
        ~normalized_types.isin(known_types),
        "TYPE",
        "Unknown or missing transaction type",
    )

    # Known varieties
    known_varieties = {
        "FNGR", "FINGER", "ROOT", "BULB",
        "GATTA", "KIZHANGU", "VIRAL",
    }
    normalized_varieties = (
        data["VARIETY"].str.strip().str.upper()
        .str.replace(" ", "", regex=False)
    )
    add_issue(
        ~normalized_varieties.isin(known_varieties),
        "VARIETY",
        "Unknown or missing variety; review required",
    )

    # Known grades
    known_grades = {
        "POLISHED", "P", "POL", "RAW",
        "UP", "UNPOL", "UNPOLISHED",
    }
    normalized_grades = data["GRADE"].str.strip().str.upper()
    add_issue(
        ~normalized_grades.isin(known_grades),
        "GRADE",
        "Unknown or missing grade; review required",
    )

    # Numeric quantity and monetary values
    for col in ["QTY", "RATE", "AMOUNT"]:
        numeric = pd.to_numeric(data[col].str.strip(), errors="coerce")
        add_issue(
            numeric.isna(),
            col,
            "Missing or non-numeric value",
        )
        add_issue(
            numeric.notna() & (numeric <= 0),
            col,
            "Value must be greater than zero; review required",
        )

    # Units
    known_units = {"BAGS", "QTL", "KG"}
    normalized_units = data["UNIT"].str.strip().str.upper()
    add_issue(
        ~normalized_units.isin(known_units),
        "UNIT",
        "Unknown or missing unit",
    )

    # Crop years: preserve existing project rules
    crop_year_map = {
        "NEW": "2025-26",
        "OLD": "2024-25",
        "2025-26": "2025-26",
        "25-26": "2025-26",
        "2026": "2025-26",
    }
    crop_text = data["CROP_YEAR"].str.strip().str.upper()
    add_issue(
        crop_text.eq(""),
        "CROP_YEAR",
        "Blank crop year; classify as Unknown during cleaning",
    )
    add_issue(
        crop_text.ne("") & ~crop_text.isin(crop_year_map),
        "CROP_YEAR",
        "Unrecognized crop year; review before cleaning",
    )

    # Mobile: only flag provided values that look implausible.
    mobile_text = data["MOBILE"].str.strip()
    mobile_digits = mobile_text.str.replace(r"\D", "", regex=True)
    mobile_invalid = (
        mobile_text.ne("")
        & ~mobile_digits.str.len().between(7, 15)
    )
    add_issue(
        mobile_invalid,
        "MOBILE",
        "Provided phone number has an unusual digit count; review without changing source",
    )

    # CURCUMIN is optional; if supplied, it must be numeric.
    curcumin_text = data["CURCUMIN"].str.strip()
    curcumin_numeric = pd.to_numeric(curcumin_text, errors="coerce")
    known_curcumin_labels = {"high", "4%"}
    curcumin_invalid = (
        curcumin_text.ne("")
        & curcumin_numeric.isna()
        & ~curcumin_text.str.casefold().isin(known_curcumin_labels)
    )
    add_issue(
        curcumin_invalid,
        "CURCUMIN",
        "Unrecognized Curcumin value; review with the business",
    )

    # REMARKS is optional. Original values are preserved unchanged.

    # Duplicate candidates: exclude personal fields from comparison.
    duplicate_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in {"PARTY_NAME", "MOBILE"}
    ]
    duplicate_mask = data.duplicated(
        subset=duplicate_columns, keep=False
    )

    add_issue(
        duplicate_mask,
        "DUPLICATE",
        "Matching transaction fields; manual duplicate review required",
    )

    duplicate_rows = data.loc[
        duplicate_mask,
        ["_source_file", "_source_row", "TXN_NO"]
    ].copy()
    duplicate_rows = duplicate_rows.rename(columns={
        "_source_file": "source_file",
        "_source_row": "source_row",
        "TXN_NO": "transaction_code",
    })
    duplicate_rows["reason"] = (
        "Matching transaction fields excluding party name and mobile; "
        "confirm before treating as a duplicate"
    )

    # Flag possible test/demo records for human review only.
    # A marker is not proof that a transaction is test data.
    marker_pattern = r"\b(?:test|demo|dummy|sample)\b"
    test_mask = pd.Series(False, index=data.index)

    for col in ["TXN_NO", "PARTY_NAME", "REMARKS"]:
        test_mask |= data[col].str.contains(
            marker_pattern, case=False, regex=True, na=False
        )

    add_issue(
        test_mask,
        "TEST_ROW_REVIEW",
        "Possible test/demo/dummy/sample marker; confirm with business",
    )

    test_rows = data.loc[
        test_mask,
        ["_source_file", "_source_row", "TXN_NO"]
    ].copy()
    test_rows = test_rows.rename(columns={
        "_source_file": "source_file",
        "_source_row": "source_row",
        "TXN_NO": "transaction_code",
    })
    test_rows["reason"] = (
        "Possible test/demo/dummy/sample marker; manual confirmation required"
    )

    # Save private reports; do not include party names or mobile numbers.
    PRIVATE_DIR.mkdir(parents=True, exist_ok=True)

    report_columns = [
        "source_file", "source_row", "transaction_code", "check", "reason"
    ]
    report = pd.DataFrame(issues, columns=report_columns)
    report.to_csv(
        PRIVATE_DIR / "validation_issues.csv", index=False, encoding="utf-8"
    )
    duplicate_rows.to_csv(
        PRIVATE_DIR / "duplicate_review.csv",
        index=False, encoding="utf-8"
    )
    test_rows.to_csv(
        PRIVATE_DIR / "test_row_review.csv",
        index=False, encoding="utf-8"
    )

    # Print a result for every column on every run.
    issue_checks = {row["check"] for row in issues}

    print(f"Files checked: {len(files)}")
    print(f"Rows checked: {len(data)}")
    print(f"Issues flagged: {len(report)}")
    print("\nValidation result by column:")

    for col in REQUIRED_COLUMNS:
        if col in issue_checks:
            count = sum(row["check"] == col for row in issues)
            print(f"REVIEW | {col}: {count} issue(s)")
        else:
            print(f"PASS   | {col}: no issues found")

    print("\nAdditional review checks:")
    for check in ["DUPLICATE", "TEST_ROW_REVIEW"]:
        count = sum(row["check"] == check for row in issues)
        print(f"REVIEW | {check}: {count} row flag(s)")

    print("\nPrivate reports saved:")
    print(PRIVATE_DIR / "validation_issues.csv")
    print(PRIVATE_DIR / "duplicate_review.csv")
    print(PRIVATE_DIR / "test_row_review.csv")


if __name__ == "__main__":
    main()
