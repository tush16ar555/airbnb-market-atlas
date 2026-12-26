select
    row_number() over (order by c.city) - 1 as city_key,
    c.city,
    c.currency,
    c.usd_rate,
    b.lat_min, b.lat_max, b.lon_min, b.lon_max
from {{ ref('city_currency') }} as c
join (
    select city,
        min(latitude) as lat_min, max(latitude) as lat_max,
        min(longitude) as lon_min, max(longitude) as lon_max
    from {{ ref('stg_listings') }}
    group by city
) as b using (city)
