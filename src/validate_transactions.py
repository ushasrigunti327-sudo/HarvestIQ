
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PRIVATE_DIR = ROOT / "data" / "private"

EXPECTED_FILES = 12

REQUIRED_COLUMNS = [
    "TXN_NO", "TXN_DATE", "TYPE", "PARTY_CODE",
    "PARTY_NAME", "MOBILE", "VILLAGE", "VARIETY",
    "GRADE", "QTY", "UNIT", "RATE", "AMOUNT",
    "MARKET", "PAY_DATE", "REMARKS", "CROP_YEAR",
    "CURCUMIN",
]

def is_blank(series):
    return series.fillna("").astype(str).str.strip().eq("")

def main():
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
        for idx in data.index[mask]:
            issues.append({
                "source_file": data.at[idx, "_source_file"],
                "source_row": data.at[idx, "_source_row"],
                "transaction_code": data.at[idx, "TXN_NO"],
                "check": check,
                "reason": reason,
            })

    # Required identifiers
    add_issue(is_blank(data["TXN_NO"]), "TXN_NO", "Blank transaction number")
    add_issue(
        is_blank(data["PARTY_CODE"]),
        "PARTY_CODE",
        "Missing party code; review required",
    )

    # Transaction dates: support common formats found in the sample.
    date_formats = [
        "%d-%m-%Y", "%d-%b-%y", "%Y-%m-%d",
        "%d/%m/%y", "%d-%m-%y", "%d/%m/%Y",
    ]

    def parse_dates(series):
        text = series.astype(str).str.strip()
        result = pd.Series(pd.NaT, index=series.index)
        blank = text.eq("")

        for fmt in date_formats:
            parsed = pd.to_datetime(text, format=fmt, errors="coerce")
            result = result.fillna(parsed)

        return result, blank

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

    # Known transaction labels: flag unknown labels without guessing.
    known_types = {
        "PUR", "PURCHASE", "KHARID", "SALE", "DESP"
    }
    normalized_types = data["TYPE"].str.strip().str.upper()
    add_issue(
        ~normalized_types.isin(known_types),
        "TYPE",
        "Unknown transaction type",
    )

    # Known variety and grade labels. Aliases are not changed here.
    known_varieties = {
        "F NGR".replace(" ", ""), "FINGER", "ROOT",
        "BULB", "GATTA", "KIZHANGU", "VIRAL",
    }
    normalized_varieties = (
        data["VARIETY"].str.strip().str.upper().str.replace(" ", "", regex=False)
    )
    add_issue(
        ~normalized_varieties.isin(known_varieties),
        "VARIETY",
        "Unknown variety; review required",
    )

    known_grades = {
        "POLISHED", "P", "POL", "RAW",
        "UP", "UNPOL", "UNPOLISHED",
    }
    normalized_grades = data["GRADE"].str.strip().str.upper()
    add_issue(
        ~normalized_grades.isin(known_grades),
        "GRADE",
        "Unknown grade; review required",
    )

    # Quantities and monetary values must be numeric.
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
            "Value must be positive; review required",
        )

    # Supported units found in the source files.
    known_units = {"BAGS", "QTL", "KG"}
    normalized_units = data["UNIT"].str.strip().str.upper()
    add_issue(
        ~normalized_units.isin(known_units),
        "UNIT",
        "Unknown or missing unit",
    )

    # Crop-year rules approved in design.md.
    crop_year_map = {
        "NEW": "2025-26",
        "OLD": "2024-25",
        "2025-26": "2025-26",
        "25-26": "2025-26",
        "2026": "2025-26",
    }
    crop_text = data["CROP_YEAR"].str.strip().str.upper()
    crop_unknown = (
        crop_text.ne("")
        & ~crop_text.isin(crop_year_map)
    )
    add_issue(
        crop_text.eq(""),
        "CROP_YEAR",
        "Blank crop year; classify as Unknown during cleaning",
    )
    add_issue(
        crop_unknown,
        "CROP_YEAR",
        "Unrecognized crop year; review before cleaning",
    )

    # Exact duplicate rows, excluding personal information.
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
        "Exact duplicate across non-personal transaction fields; review",
    )

    # Never include party names or mobile numbers in the report.
    report_columns = [
        "source_file", "source_row", "transaction_code",
        "check", "reason",
    ]
    report = pd.DataFrame(issues, columns=report_columns)

    PRIVATE_DIR.mkdir(parents=True, exist_ok=True)
    report_path = PRIVATE_DIR / "validation_issues.csv"
    report.to_csv(report_path, index=False)

    print(f"Files checked: {len(files)}")
    print(f"Rows checked: {len(data)}")
    print(f"Issues flagged: {len(report)}")
    print(f"Report saved privately: {report_path}")
    print("\nIssue counts by check:")
    if report.empty:
        print("No issues flagged.")
    else:
        print(report["check"].value_counts().to_string())

if __name__ == "__main__":
    main()
