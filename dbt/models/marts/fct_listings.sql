-- Grain: one row per listing.
with priced as (
    select
        l.*,
        c.city_key,
        -- round_even matches how Python rounds, so results equal the first version
        cast(round_even(l.price_local * c.usd_rate, 0) as integer) as price_usd
    from {{ ref('stg_listings') }} as l
    join {{ ref('dim_city') }} as c using (city)
),
limits as (
    select city, room_type,
        quantile_cont(price_usd, 0.25) as q1,
        quantile_cont(price_usd, 0.75) as q3
    from priced
    group by city, room_type
)
select
    p.source_row,
    p.listing_id,
    p.name,
    p.city_key,
    n.neighbourhood_key,
    h.host_key,
    t.property_key,
    p.room_type,
    p.price_usd,
    (p.price_usd > m.q3 + 3 * (m.q3 - m.q1) or p.price_usd <= 0) as is_price_outlier,
    p.accommodates,
    p.bedrooms,
    p.minimum_nights,
    p.amenities,
    p.latitude,
    p.longitude,
    p.is_superhost,
    p.is_instant_bookable,
    p.is_identity_verified,
    p.has_profile_pic,
    p.host_since,
    p.host_response_time,
    p.host_response_rate,
    p.host_acceptance_rate,
    p.host_total_listings_count,
    p.review_scores_rating,
    p.review_scores_accuracy,
    p.review_scores_cleanliness,
    p.review_scores_checkin,
    p.review_scores_communication,
    p.review_scores_location,
    p.review_scores_value
from priced as p
join limits as m using (city, room_type)
join {{ ref('dim_neighbourhood') }} as n using (city, neighbourhood)
join {{ ref('dim_host') }} as h using (host_id)
join {{ ref('dim_property_type') }} as t
    on t.source_type = upper(left(p.property_text, 1)) || substr(p.property_text, 2)
