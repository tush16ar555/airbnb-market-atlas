-- The same name can occur in two cities, so the key is city plus name.
select
    row_number() over (order by city, neighbourhood) - 1 as neighbourhood_key,
    city,
    neighbourhood
from {{ ref('stg_listings') }}
group by city, neighbourhood
