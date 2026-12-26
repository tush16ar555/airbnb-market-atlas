# Airbnb Market Atlas

A multi-page, cross-filtered interactive dashboard for **279,712 Airbnb listings and 5.37 million reviews across 10 cities** (Bangkok, Cape Town, Hong Kong, Istanbul, Mexico City, New York, Paris, Rio de Janeiro, Rome, Sydney), with real OpenStreetMap basemaps and neighbourhood boundaries.

## Pages
Overview · Pricing · Hosts · Map & neighbourhoods · Reviews & ratings · Property & rooms · Trends · Team lenses (finance, operations, marketing, strategy segment comparison) · Data pipeline.

## Features
- One set of global filters (city, neighbourhood, room type, property type, price, review years, rating, superhost, instant book, outliers) shared by every page.
- Click any bar, row, dot or neighbourhood to cross-filter; drill down city → neighbourhood → listing → host portfolio.
- Real maps: streets, water, parks, coastline, Inside Airbnb neighbourhood boundaries; choropleth by price, rating, listings or revenue; pan, zoom and pinch.
- Search, sortable top/bottom-N tables, CSV export, saved views, light/dark theme, tooltips, KPI deltas, outlier and anomaly flags.

## Run locally
The dashboard is static. Serve the `dashboard/` folder over HTTP (it fetches its JSON files):

```bash
cd dashboard && python3 -m http.server 8000
# open http://localhost:8000
```

## Rebuild the data
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
./run.sh
```

`run.sh` takes well under a minute on a laptop-sized machine and does four things:

1. **Load** (`pipeline/load.py`): reads the two CSVs into DuckDB, checks the expected columns are there, and repairs garbled text.
2. **Model and test** (`dbt/`): builds a star schema and runs 28 data tests. A failed test stops the run before anything is exported.
3. **Export** (`pipeline/export.py`): packs the tables into the compact files the browser loads.
4. **Check** (`tests/`): confirms the exported files are complete and that packing is reversible.

GitHub Actions runs the same script on every push to `main` and on pull requests, and fails if the committed dashboard files differ from what the pipeline produces.

```
Listings.csv.gz ─┐                 ┌─ dim_city, dim_neighbourhood ─┐
                 ├─ raw ─ staging ─┼─ dim_host, dim_property_type ─┼─ fct_listings ───────┬─ listings.json
Reviews.csv.gz ──┘                 └─ fct_reviews_monthly ─────────┴──────────────────────┴─ names.json
```

The data is a fixed snapshot (reviews from November 2008 to March 2021). There is no scheduled download: Inside Airbnb, the public source of newer listings, [asks people](https://insideairbnb.com/data-policies/) not to scrape the site or republish the data.

## What the pipeline changed
The first version of the data was built by one script. `pipeline/compare.py` compares the two outputs: 47 of 51 columns and lists are identical. The differences are corrections:

| Change | Effect |
|---|---|
| Listing names were garbled ("PÃ¨re Lachaise") | 38,256 names repaired |
| Large values were cut to fit the packed format without warning | Corrected host listing totals (396 listings), amenity counts (81) and minimum nights (1) |

One dashboard formula was also corrected. Estimated revenue counted reviews from 2014 and earlier but not those years, which overstated it by 3.5% ($2,576 against $2,488 per listing across all cities).

## Repository layout
| Path | What it is |
|---|---|
| `dashboard/index.html` | The whole app (HTML, CSS, JS; no build step) |
| `dashboard/listings.json`, `names.json`, `pipeline.json` | Written by the pipeline: listings, names and IDs, and the run report behind the Data pipeline page |
| `dashboard/maps/map-<n>.json` | Simplified basemap and neighbourhood layers per city (n = city index, alphabetical) |
| `pipeline/`, `dbt/`, `tests/`, `run.sh` | The data pipeline |
| `data/` | Source data (gzipped to stay under GitHub's 100 MB file limit) plus data dictionaries |
| `scripts/` | One-off scripts that built the maps. They use absolute paths near the top; adjust them before rerunning |

## Method notes
- Listing names were decoded with the wrong character set twice. `pipeline/text.py` undoes both steps.
- Prices are nightly asking prices converted to USD at fixed early-2021 rates: EUR 1.21, AUD 0.77, BRL 0.185, TRY 0.14, MXN 0.049, THB 0.033, ZAR 0.067, HKD 0.129.
- Estimated occupancy and revenue are proxies from review counts: reviews per year ÷ 50% review rate × stay length (minimum nights, at least 3), capped at 70% occupancy; price outliers excluded.
- Price outliers: above Q3 + 3×IQR (or zero) within the same city and room type.
- There is no review text in the data, so ratings stand in for sentiment.

## Attribution
Map data © OpenStreetMap contributors (ODbL). Neighbourhood boundaries: Inside Airbnb (CC BY 4.0). Coastline: geo-maps (derived from OpenStreetMap).
