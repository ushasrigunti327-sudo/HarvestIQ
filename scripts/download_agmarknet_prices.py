
import os
import time
import requests
import pandas as pd
from pathlib import Path

API_URL = "https://api.data.gov.in/resource/35985678-0d79-46b4-9ed6-6f13308a1d24"

API_KEY = os.environ.get("DATA_GOV_IN_API_KEY")
if not API_KEY:
    raise SystemExit(
        "Missing DATA_GOV_IN_API_KEY environment variable. "
        "Set your API key in PowerShell before running this script."
    )

START_DATE = pd.Timestamp("2025-12-01")
END_DATE = pd.Timestamp("2026-11-30")
PAGE_SIZE = 1000

OUTPUT_DIR = Path("data/raw")
OUTPUT_FILE = OUTPUT_DIR / "data_gov_in_Erode_Turmeric_Prices_2025-12_to_2026-11.csv"

session = requests.Session()
session.headers.update({"User-Agent": "HarvestIQ-DataCollection/1.0"})


def fetch_date(date):
    date_filter = date.strftime("%d-%m-%Y")
    all_records = []
    offset = 0

    while True:
        params = {
            "api-key": API_KEY,
            "format": "json",
            "limit": PAGE_SIZE,
            "offset": offset,
            "filters[State]": "Tamil Nadu",
            "filters[District]": "Erode",
            "filters[Commodity]": "Turmeric",
            "filters[Arrival_Date]": date_filter,
        }

        response = session.get(API_URL, params=params, timeout=60)
        response.raise_for_status()
        payload = response.json()

        if payload.get("status") != "ok":
            raise RuntimeError(
                f"API error for {date_filter}: {payload}"
            )

        records = payload.get("records", [])
        all_records.extend(records)

        total = int(payload.get("total", len(records)))
        if not records or len(all_records) >= total:
            break

        offset += len(records)

        if offset > 100000:
            raise RuntimeError("Unexpected pagination; stopping safely.")

    return all_records


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    records = []
    dates_with_data = []
    errors = []

    dates = pd.date_range(START_DATE, END_DATE, freq="D")
    print(f"Checking {len(dates)} dates...")

    for index, date in enumerate(dates, start=1):
        try:
            daily_records = fetch_date(date)
            records.extend(daily_records)

            if daily_records:
                dates_with_data.append(date.strftime("%Y-%m-%d"))

            if index % 30 == 0 or index == len(dates):
                print(
                    f"Checked {index}/{len(dates)} dates; "
                    f"records collected: {len(records)}"
                )

            time.sleep(0.15)

        except Exception as exc:
            errors.append({
                "date": date.strftime("%Y-%m-%d"),
                "error": str(exc),
            })
            print(f"ERROR on {date:%Y-%m-%d}: {exc}")

    if records:
        df = pd.DataFrame(records)

        if "Arrival_Date" in df.columns:
            df["Arrival_Date"] = pd.to_datetime(
                df["Arrival_Date"], dayfirst=True, errors="coerce"
            )

        df = df.drop_duplicates()
        df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")

        print(f"\nSaved {len(df)} unique records to: {OUTPUT_FILE}")
        if "Arrival_Date" in df.columns:
            print(
                "Actual data range:",
                df["Arrival_Date"].min(),
                "to",
                df["Arrival_Date"].max(),
            )
        if "Market" in df.columns:
            print("\nRecords by market:")
            print(df["Market"].value_counts().to_string())
    else:
        print("\nNo records collected; no CSV was written.")

    print(f"\nDates with data: {len(set(dates_with_data))}/{len(dates)}")
    print(f"Dates with API errors: {len(errors)}")

    if errors:
        error_file = OUTPUT_DIR / "data_gov_in_price_download_errors.csv"
        pd.DataFrame(errors).to_csv(error_file, index=False)
        print(f"Error details saved to: {error_file}")

    if records:
        print("\nNote: This dataset contains prices, not arrival quantities.")


if __name__ == "__main__":
    main()
