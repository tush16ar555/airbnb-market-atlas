-- The 22 most common property types keep their name; the long tail becomes "Other".
with counted as (
    select
        upper(left(property_text, 1)) || substr(property_text, 2) as property_type,
        count(*)        as listings,
        min(source_row) as first_seen
    from {{ ref('stg_listings') }}
    group by 1
),
ranked as (
    select *, row_number() over (order by listings desc, first_seen) as position
    from counted
)
select
    property_type                       as source_type,
    case when position <= 22 then property_type else 'Other' end as property_type,
    least(position, 23) - 1             as property_key
from ranked
