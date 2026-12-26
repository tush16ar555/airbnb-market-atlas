"""Step 3. Turn the tested tables into the compact files the dashboard loads.

The browser needs 279,712 listings at once. As ordinary JSON that is far too
large, so each column becomes one long string in which every value takes a fixed
number of characters (base 64). The dashboard's decode() function reverses it.
"""
import json
import os
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DB = Path(os.environ.get("ATLAS_DB", ROOT / "build" / "atlas.duckdb"))
OUT = Path(os.environ.get("ATLAS_OUT", ROOT / "dashboard"))
RUN_RESULTS = ROOT / "build" / "target" / "run_results.json"

ALPHABET = np.frombuffer(
    b"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_", dtype=np.uint8
)
ROOMS = ["Entire place", "Private room", "Hotel room", "Shared room"]
RESPONSE_TIMES = ["within an hour", "within a few hours", "within a day", "a few days or more"]
AMENITIES = [
    "Wifi", "Kitchen", "Air conditioning", "Heating", "Washer", "Dryer", "TV",
    "Dedicated workspace", "Elevator", "Free parking on premises", "Pool", "Gym",
    "Dishwasher", "Patio or balcony", "Private entrance", "Breakfast", "Hot tub",
    "Self check-in", "Coffee maker", "Long term stays allowed", "Host greets you",
    "Garden or backyard", "Pets allowed", "Smoke alarm",
]
YEARS = list(range(2014, 2022))  # 2014 also holds everything earlier


def pack(values, width: int) -> str:
    """Write each number as `width` base-64 characters, most significant first."""
    v = np.asarray(values, dtype=np.int64)
    if len(v) and (v.min() < 0 or v.max() >= 64**width):
        raise ValueError(f"values {v.min()}..{v.max()} do not fit in {width} characters")
    digits = np.stack([(v // 64**k) % 64 for k in range(width - 1, -1, -1)], axis=1)
    return ALPHABET[digits].tobytes().decode("ascii")


def unpack(text: str, width: int) -> np.ndarray:
    """The reverse of pack(). The dashboard does the same in JavaScript."""
    lookup = np.zeros(128, dtype=np.int64)
    lookup[ALPHABET] = np.arange(64)
    digits = lookup[np.frombuffer(text.encode("ascii"), dtype=np.uint8)].reshape(-1, width)
    return digits @ (64 ** np.arange(width - 1, -1, -1))


def position(col: str, options: list[str], first: int = 0) -> str:
    """SQL that turns a label into its place in a list."""
    cases = " ".join(f"when '{o}' then {i + first}" for i, o in enumerate(options))
    return f"case {col} {cases} else 0 end"


def optional(col: str, times: int = 1) -> str:
    """0 means missing, so a real value v is stored as v + 1."""
    return f"coalesce(cast(round_even({col} * {times}, 0) as integer), -1) + 1"


def month_number(col: str) -> str:
    """Months since December 2007, so January 2008 is 1. 0 means missing."""
    return f"coalesce((year({col}) - 2008) * 12 + month({col}), 0)"


# name in the file: (SQL expression, characters per value)
COLUMNS = {
    "ci": ("city_key", 1),
    "nb": ("neighbourhood_key", 2),
    "rm": (position("room_type", ROOMS), 1),
    "pi": ("property_key", 1),
    "usd": ("price_usd", 3),
    "acc": ("accommodates", 1),
    "bd": (optional("bedrooms"), 1),
    "rat": (optional("review_scores_rating"), 2),
    "sAcc": (optional("review_scores_accuracy"), 1),
    "sCln": (optional("review_scores_cleanliness"), 1),
    "sChk": (optional("review_scores_checkin"), 1),
    "sCom": (optional("review_scores_communication"), 1),
    "sLoc": (optional("review_scores_location"), 1),
    "sVal": (optional("review_scores_value"), 1),
    # five yes/no answers stored in the bits of one number
    "fl": ("coalesce(is_superhost, false)::int + 2 * coalesce(is_instant_bookable, false)::int"
           " + 4 * coalesce(is_identity_verified, false)::int"
           " + 8 * coalesce(has_profile_pic, false)::int + 16 * is_price_outlier::int", 1),
    "hi": ("host_key", 3),
    "hs": (month_number("f.host_since"), 2),
    "rt": (position("host_response_time", RESPONSE_TIMES, first=1), 1),
    "rr": (optional("host_response_rate", 100), 2),
    "ar": (optional("host_acceptance_rate", 100), 2),
    "hl": ("coalesce(host_total_listings_count, 0)::int", 3),
    # position inside the city's bounding box, 0 to 4095
    "la": ("round_even((latitude - lat_min) / (lat_max - lat_min) * 4095, 0)::int", 2),
    "lo": ("round_even((longitude - lon_min) / (lon_max - lon_min) * 4095, 0)::int", 2),
    "mn": ("minimum_nights", 3),
    "amc": ("json_array_length(amenities)", 2),
    # one bit per amenity in AMENITIES
    "amm": (" + ".join(
        f"list_contains(amenities::varchar[], '{a}')::int * {1 << i}" for i, a in enumerate(AMENITIES)
    ), 4),
    "fr": (month_number("first_month"), 2),
    "lr": (month_number("last_month"), 2),
    **{f"y{y}": (f"coalesce(y{y}, 0)::int", 2) for y in YEARS},
}


def build_listings(con) -> dict:
    per_year = ", ".join(
        f"sum(reviews) filter (where greatest(year(review_month), 2014) = {y}) as y{y}" for y in YEARS
    )
    select = ", ".join(f'{sql} as "{name}"' for name, (sql, _) in COLUMNS.items())
    table = con.execute(f"""
        with activity as (
            select listing_id, min(review_month) as first_month, max(review_month) as last_month, {per_year}
            from fct_reviews_monthly group by listing_id
        )
        select {select}
        from fct_listings as f
        join dim_city using (city_key)
        left join activity using (listing_id)
        order by source_row
    """).fetchnumpy()

    cities = con.execute("select * from dim_city order by city_key").df()
    meta = {
        "cities": cities.city.tolist(),
        "fx": {r.city: [r.currency, r.usd_rate] for r in cities.itertuples()},
        "rooms": ROOMS,
        "props": [r[0] for r in con.execute(
            "select any_value(property_type) from dim_property_type group by property_key order by property_key"
        ).fetchall()],
        "amen": AMENITIES,
        "rt": RESPONSE_TIMES,
        "years": YEARS,
        "nbs": [list(r) for r in con.execute(
            "select city_key, neighbourhood from dim_neighbourhood join dim_city using (city)"
            " order by neighbourhood_key"
        ).fetchall()],
        "bbox": {str(r.city_key): [r.lat_min, r.lat_max, r.lon_min, r.lon_max] for r in cities.itertuples()},
        # reviews per city, room type and month, for the seasonality chart
        "cube": [list(r) for r in con.execute(f"""
            select city_key, {position("room_type", ROOMS)} as rm, {month_number("review_month")} as m,
                   sum(reviews)::int
            from fct_reviews_monthly join fct_listings using (listing_id)
            group by 1, 2, 3 order by 1, 2, 3
        """).fetchall()],
        "reviewsTotal": con.execute("select count(*) from stg_reviews").fetchall()[0][0],
        "reviewRange": [str(d) for d in con.execute(
            "select min(review_date), max(review_date) from stg_reviews"
        ).fetchall()[0]],
    }
    return {
        "n": len(table["ci"]),
        "w": {name: width for name, (_, width) in COLUMNS.items()},
        "c": {name: pack(table[name], width) for name, (_, width) in COLUMNS.items()},
        "meta": meta,
    }


def build_names(con) -> dict:
    rows = con.execute("select listing_id, left(coalesce(name, ''), 60) from fct_listings order by source_row")
    ids, names = zip(*rows.fetchall())
    hosts = [r[0] for r in con.execute("select host_id from dim_host order by host_key").fetchall()]
    return {"id": list(ids), "name": list(names), "host": hosts}


def build_report(con) -> dict:
    """What the Data pipeline page shows. Every number here comes from this run."""
    def one(sql):
        return con.execute(sql).fetchall()[0][0]

    results = json.loads(RUN_RESULTS.read_text())["results"]
    tests = [r for r in results if r["unique_id"].startswith("test.")]
    tables = ["raw.listings", "raw.reviews", "dim_city", "dim_neighbourhood", "dim_host",
              "dim_property_type", "fct_listings", "fct_reviews_monthly"]
    return {
        "tables": [[t, one(f"select count(*) from {t}")] for t in tables],
        "tests": sorted([r["unique_id"].split(".")[2], r["status"]] for r in tests),
        "quality": [
            ["Listings with no rating", one("select count(*) from fct_listings where review_scores_rating is null")],
            ["Listings with no bedroom count", one("select count(*) from fct_listings where bedrooms is null")],
            ["Listings priced at $0 after conversion", one("select count(*) from fct_listings where price_usd = 0")],
            ["Listings flagged as price outliers", one("select count(*) from fct_listings where is_price_outlier")],
            ["Reviews filed under two listings", one(
                "select count(*) from (select review_id from stg_reviews group by 1 having count(*) > 1)")],
        ],
    }


def main() -> None:
    con = duckdb.connect(str(DB), read_only=True)
    files = {"listings.json": build_listings(con), "names.json": build_names(con),
             "pipeline.json": build_report(con)}
    for name, content in files.items():
        path = OUT / name
        path.write_text(json.dumps(content, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
        print(f"{name}: {path.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
