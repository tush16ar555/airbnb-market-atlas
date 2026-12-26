select
    row_number() over (order by min(source_row)) - 1 as host_key,
    host_id,
    min(host_since)                                  as host_since,
    count(*)                                         as listings_in_data
from {{ ref('stg_listings') }}
group by host_id
