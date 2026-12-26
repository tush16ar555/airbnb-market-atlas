"""Step 1. Load the source CSVs into DuckDB as raw tables.

The only change made to the data here is repairing garbled text. Everything
else (types, business rules, joins) happens in dbt, where it is tested.
"""
import os
import sys
from pathlib import Path

import duckdb
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.text import repair  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DB = Path(os.environ.get("ATLAS_DB", ROOT / "build" / "atlas.duckdb"))


def expected_columns(table: str) -> list[str]:
    """The data dictionaries shipped with the source say which columns to expect."""
    return pd.read_csv(DATA / f"{table}_data_dictionary.csv")["Field"].str.strip().tolist()


def main() -> None:
    DB.parent.mkdir(exist_ok=True)
    DB.unlink(missing_ok=True)

    # The file mixes valid and invalid UTF-8, so read raw bytes as Latin-1 and repair after.
    listings = pd.read_csv(DATA / "Listings.csv.gz", encoding="latin-1", low_memory=False)
    missing = set(expected_columns("Listings")) - set(listings.columns)
    if missing:
        sys.exit(f"Listings.csv.gz is missing columns: {sorted(missing)}")
    for col in ("name", "neighbourhood"):
        listings[col] = listings[col].map(repair)
    listings.insert(0, "source_row", range(len(listings)))

    con = duckdb.connect(str(DB))
    con.execute("create schema raw")
    con.register("listings_df", listings)
    con.execute("create table raw.listings as select * from listings_df")
    con.execute(
        "create table raw.reviews as select * from read_csv(?, header = true)",
        [str(DATA / "Reviews.csv.gz")],
    )
    for table in ("listings", "reviews"):
        rows = con.execute(f"select count(*) from raw.{table}").fetchall()[0][0]
        print(f"raw.{table}: {rows:,} rows")
    con.close()


if __name__ == "__main__":
    main()
