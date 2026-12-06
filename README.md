# Airbnb Market Atlas

A multi-page, cross-filtered interactive dashboard for **279,712 Airbnb listings and 5.37 million reviews across 10 cities** (Bangkok, Cape Town, Hong Kong, Istanbul, Mexico City, New York, Paris, Rio de Janeiro, Rome, Sydney), with real OpenStreetMap basemaps and neighbourhood boundaries.

## Pages
Overview · Pricing · Hosts · Map & neighbourhoods · Reviews & ratings · Property & rooms · Trends · Team lenses (finance, operations, marketing, strategy segment comparison).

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

## Repository layout
| Path | What it is |
|---|---|
| `dashboard/index.html` | The whole app (HTML, CSS, JS; no build step) |
| `dashboard/listings.json` | All listings, packed as fixed-width base64 columns (decoded in the browser) |
| `dashboard/names.json` | Listing names, listing IDs and host IDs (loaded lazily for search and tables) |
| `dashboard/maps/map-<n>.json` | Simplified basemap and neighbourhood layers per city (n = city index, alphabetical) |
| `data/Listings.csv.gz`, `data/Reviews.csv.gz` | Source data (gzipped to stay under GitHub's 100 MB file limit) plus data dictionaries |
| `scripts/prep.py` | Builds `listings.json` and `names.json` from the CSVs |
| `scripts/fetch_map_data.py` | Downloads OSM (Overpass) layers and Inside Airbnb boundaries |
| `scripts/buildmaps.py`, `scripts/addsea.py` | Simplifies map data into `dashboard/maps/` (needs `shapely` and the npm packages `@geo-maps/earth-seas-1m`, `@geo-maps/earth-lands-1m`) |

The scripts were written for the original build environment and use absolute paths near the top; adjust them before rerunning.

## Method notes
- Listings.csv is Latin-1 with UTF-8 mojibake; names are repaired with `s.encode('latin-1').decode('utf-8')`.
- Prices are nightly asking prices converted to USD at fixed early-2021 rates: EUR 1.21, AUD 0.77, BRL 0.185, TRY 0.14, MXN 0.049, THB 0.033, ZAR 0.067, HKD 0.129.
- Estimated occupancy and revenue are proxies from review counts: reviews per year ÷ 50% review rate × stay length (minimum nights, at least 3), capped at 70% occupancy; price outliers excluded.
- Price outliers: above Q3 + 3×IQR (or zero) within the same city and room type.
- There is no review text in the data, so ratings stand in for sentiment.

## Attribution
Map data © OpenStreetMap contributors (ODbL). Neighbourhood boundaries: Inside Airbnb (CC BY 4.0). Coastline: geo-maps (derived from OpenStreetMap).
