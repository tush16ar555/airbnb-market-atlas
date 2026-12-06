"""Download OpenStreetMap layers (Overpass) and Inside Airbnb neighbourhood boundaries.
Run on a machine with internet access: python3 fetch_map_data.py OUT_DIR
Writes osm-<slug>.json and nb-<slug>.geojson for the 10 cities."""
import json, re, sys, time, urllib.parse, urllib.request, os
OUT = sys.argv[1] if len(sys.argv) > 1 else 'abnb-maps'; os.makedirs(OUT, exist_ok=True)
UA = {'User-Agent': 'map-data-fetch/1.0'}
CITIES = {'bangkok': (13.52765,100.32982,13.95394,100.92344), 'cape-town': (-34.2644,18.31941,-33.51615,18.94104),
 'hong-kong': (22.1609,113.85649,22.5582,114.3614), 'istanbul': (40.81332,28.01899,41.48373,29.90896),
 'mexico-city': (19.16914,-99.33963,19.55734,-98.96297), 'new-york': (40.50868,-74.23986,40.91214,-73.71087),
 'paris': (48.81317,2.22868,48.90491,2.46705), 'rio-de-janeiro': (-23.07292,-43.70479,-22.74982,-43.10486),
 'rome': (41.65701,12.23773,42.12174,12.82626), 'sydney': (-34.13559,150.60196,-33.4003,151.33981)}
PATHS = {'paris':'france/ile-de-france/paris','new-york':'united-states/ny/new-york-city','sydney':'australia/nsw/sydney','rome':'italy/lazio/rome',
 'rio-de-janeiro':'brazil/rj/rio-de-janeiro','istanbul':'turkey/marmara/istanbul','mexico-city':'mexico-city','bangkok':'thailand/central-thailand/bangkok',
 'cape-town':'south-africa/wc/cape-town','hong-kong':'china/hk/hong-kong'}
def q(bb, roads):
    b = ','.join(map(str, bb))
    return (f'[out:json][timeout:300];(way["highway"~"^({roads})$"]({b});way["natural"="water"]({b});'
            f'way["waterway"~"^(river|riverbank|canal)$"]({b});relation["natural"="water"]({b});way["natural"="coastline"]({b});'
            f'way["leisure"="park"]({b});way["landuse"="forest"]({b}););out geom qt;')
def post(query):
    for ep in ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter']:
        for k in range(6):
            try:
                req = urllib.request.Request(ep, data=urllib.parse.urlencode({'data': query}).encode(), headers=UA)
                return urllib.request.urlopen(req, timeout=400).read()
            except Exception as e:
                print('  retry', ep, e); time.sleep(10 * 2 ** k)
    return None
for slug, bb in CITIES.items():
    print('OSM', slug)
    data = post(q(bb, 'motorway|trunk|primary|secondary|tertiary')) or post(q(bb, 'motorway|trunk|primary|secondary'))
    if data: open(f'{OUT}/osm-{slug}.json', 'wb').write(data)
page = urllib.request.urlopen(urllib.request.Request('https://insideairbnb.com/get-the-data/', headers=UA)).read().decode()
links = set(re.findall(r'https?://data\.insideairbnb\.com/[^"\']+/visualisations/neighbourhoods\.geojson', page))
for slug, path in PATHS.items():
    m = sorted(l for l in links if path in l)
    if m:
        print('NB', slug, m[-1]); open(f'{OUT}/nb-{slug}.geojson', 'wb').write(urllib.request.urlopen(urllib.request.Request(m[-1], headers=UA)).read())
