
from pathlib import Path
import pandas as pd

# Project paths
ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PRIVATE_DIR = ROOT / "data" / "private"
PROCESSED_DIR = ROOT / "data" / "processed"

EXPECTED_FILES = 12
EXPECTED_ROWS = 2476

VALID_UNITS = {"BAGS", "KG", "QTL"}
FARMER_TYPES = {"PUR", "PURCHASE", "KHARID"}
BUYER_TYPES = {"SALE", "DESP"}


def load_monthly_files():
    """Load all original monthly transaction files."""

    files = sorted(RAW_DIR.glob("*.csv"))

    if len(files) != EXPECTED_FILES:
        raise ValueError(
            f"Expected {EXPECTED_FILES} files, found {len(files)}."
        )

    frames = []

    for file in files:
        df = pd.read_csv(
            file,
            dtype=str,
            keep_default_na=False
        )

        df["SOURCE_FILE"] = file.name
        df["SOURCE_ROW"] = range(2, len(df) + 2)

        frames.append(df)

    data = pd.concat(frames, ignore_index=True)

    print(f"Files loaded: {len(files)}")
    print(f"Transaction rows: {len(data)}")

    if len(data) != EXPECTED_ROWS:
        raise ValueError(
            f"Expected {EXPECTED_ROWS} rows, found {len(data)}."
        )

    return data


def classify_party_type(value):
    """Classify the party based on transaction type."""

    value = str(value).strip().upper()

    if value in FARMER_TYPES:
        return "FARMER"

    if value in BUYER_TYPES:
        return "BUYER"

    return "REVIEW"


def standardise_quantity(data):
    """Convert quantities into quintals without changing source values."""

    qty = pd.to_numeric(data["QTY"], errors="coerce")
    unit = data["UNIT"].astype(str).str.strip().str.upper()

    data["QTY_QTL"] = float("nan")

    data.loc[unit == "QTL", "QTY_QTL"] = qty[unit == "QTL"]
    data.loc[unit == "KG", "QTY_QTL"] = qty[unit == "KG"] / 100
    data.loc[unit == "BAGS", "QTY_QTL"] = (
        qty[unit == "BAGS"] * 70 / 100
    )

    return data


def check_quantity_conversion(data):
    """Validate all source quantities and units."""

    qty = pd.to_numeric(data["QTY"], errors="coerce")
    unit = data["UNIT"].astype(str).str.strip().str.upper()

    valid_rows = (
        qty.notna()
        & (qty > 0)
        & unit.isin(VALID_UNITS)
    )

    if not valid_rows.all():
        raise ValueError(
            f"{(~valid_rows).sum()} rows have invalid quantities or units."
        )

    if data["QTY_QTL"].isna().any():
        raise ValueError("Some quantities were not converted.")

    print("All quantity conversion checks passed.")


def create_anonymised_ids(data):
    """
    Create provisional IDs using party role, existing code and name.

    Missing identifiers receive individual review IDs.
    Conflicting identities are not automatically merged.
    """

    data = data.copy()

    data["PARTY_ROLE"] = data["TYPE"].apply(classify_party_type)

    if (data["PARTY_ROLE"] == "REVIEW").any():
        raise ValueError(
            "Unclassified transaction types exist. Review before processing."
        )

    data["PARTY_CODE"] = data["PARTY_CODE"].astype(str).str.strip()
    data["PARTY_NAME"] = data["PARTY_NAME"].astype(str).str.strip()

    data["_CODE_KEY"] = data["PARTY_CODE"].str.upper()
    data["_NAME_KEY"] = data["PARTY_NAME"].str.upper()

    data["_NEEDS_REVIEW"] = (
        data["_CODE_KEY"].eq("")
        | data["_NAME_KEY"].eq("")
    )

    # Create unique existing identity combinations.
    known = data.loc[~data["_NEEDS_REVIEW"]]

    identity_pairs = (
        known[
            ["PARTY_ROLE", "_CODE_KEY", "_NAME_KEY"]
        ]
        .drop_duplicates()
        .sort_values(
            ["PARTY_ROLE", "_CODE_KEY", "_NAME_KEY"]
        )
        .reset_index(drop=True)
    )

    identity_map = {}

    # Generate separate farmer and buyer ID sequences.
    for role, prefix in [
        ("FARMER", "FARMER"),
        ("BUYER", "BUYER")
    ]:

        role_pairs = identity_pairs[
            identity_pairs["PARTY_ROLE"] == role
        ]

        for number, (_, row) in enumerate(
            role_pairs.iterrows(), start=1
        ):

            key = (
                role,
                row["_CODE_KEY"],
                row["_NAME_KEY"]
            )

            identity_map[key] = f"{prefix}_{number:03d}"

    # Assign IDs to every transaction.
    party_ids = []
    review_status = []

    missing_counters = {
        "FARMER": 0,
        "BUYER": 0
    }

    for _, row in data.iterrows():

        role = row["PARTY_ROLE"]

        if row["_NEEDS_REVIEW"]:

            missing_counters[role] += 1

            party_id = (
                f"{role}_REVIEW_{missing_counters[role]:03d}"
            )

            status = "REVIEW_REQUIRED"

        else:

            key = (
                role,
                row["_CODE_KEY"],
                row["_NAME_KEY"]
            )

            party_id = identity_map[key]
            status = "PROVISIONAL_ID"

        party_ids.append(party_id)
        review_status.append(status)

    data["PARTY_ID"] = party_ids
    data["IDENTITY_STATUS"] = review_status

    # Save original identity information privately.
    PRIVATE_DIR.mkdir(parents=True, exist_ok=True)

    mapping = data[
        [
            "PARTY_ROLE",
            "PARTY_CODE",
            "PARTY_NAME",
            "PARTY_ID",
            "IDENTITY_STATUS",
            "SOURCE_FILE",
            "SOURCE_ROW"
        ]
    ].drop_duplicates()

    mapping.to_csv(
        PRIVATE_DIR / "identity_mapping.csv",
        index=False
    )

    print("\nANONYMISATION SUMMARY")
    print("---------------------")

    farmer_ids = data.loc[
        data["PARTY_ROLE"] == "FARMER", "PARTY_ID"
    ].nunique()

    buyer_ids = data.loc[
        data["PARTY_ROLE"] == "BUYER", "PARTY_ID"
    ].nunique()

    review_count = (
        data["IDENTITY_STATUS"] == "REVIEW_REQUIRED"
    ).sum()

    print(f"Farmer IDs assigned: {farmer_ids}")
    print(f"Buyer IDs assigned: {buyer_ids}")
    print(f"Records requiring review: {review_count}")

    return data


def create_clean_transactions(data):
    """Export transactions without direct personal identifiers."""

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    sensitive_columns = [
        "PARTY_CODE",
        "PARTY_NAME",
        "MOBILE",
        "VILLAGE",
        "REMARKS",
        "_CODE_KEY",
        "_NAME_KEY",
        "_NEEDS_REVIEW"
    ]

    output = data.drop(
        columns=sensitive_columns,
        errors="ignore"
    ).copy()

    output.to_csv(
        PROCESSED_DIR / "transactions_cleaned.csv",
        index=False
    )

    print("\nCLEAN TRANSACTION OUTPUT")
    print("------------------------")
    print(f"Exported rows: {len(output)}")
    print("Output: data/processed/transactions_cleaned.csv")

    return output


def test_quantity_conversion():
    """Test all three supported unit conversions."""

    test_data = pd.DataFrame({
        "QTY": ["10", "500", "10"],
        "UNIT": ["BAGS", "KG", "QTL"]
    })

    result = standardise_quantity(test_data)

    expected = [7.0, 5.0, 10.0]

    assert result["QTY_QTL"].tolist() == expected
    assert result["QTY"].tolist() == ["10", "500", "10"]
    assert result["UNIT"].tolist() == ["BAGS", "KG", "QTL"]

    print("Quantity conversion tests passed.")


def main():

    print("Starting HarvestIQ cleaning pipeline...")

    test_quantity_conversion()

    print("\nLoading monthly transaction files...")
    data = load_monthly_files()

    print("\nStandardising quantities...")
    data = standardise_quantity(data)
    check_quantity_conversion(data)

    print("\nCreating anonymised party IDs...")
    data = create_anonymised_ids(data)

    print("\nCreating cleaned transaction dataset...")
    output = create_clean_transactions(data)

    # Final output checks.
    assert len(output) == EXPECTED_ROWS
    assert "PARTY_ID" in output.columns
    assert "PARTY_NAME" not in output.columns
    assert "PARTY_CODE" not in output.columns
    assert "MOBILE" not in output.columns

    print("\nFINAL CHECKS PASSED")
    print("Original CSV files remain unchanged.")
    print("Private identity mapping saved separately.")
    print("Processing completed successfully.")


if __name__ == "__main__":
    main()
