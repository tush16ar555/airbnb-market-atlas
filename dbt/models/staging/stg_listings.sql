-- One row per listing, typed, with yes/no fields as booleans.
select
    source_row,
    listing_id,
    name,
    host_id,
    try_cast(host_since as date)                    as host_since,
    host_response_time,
    host_response_rate,
    host_acceptance_rate,
    host_is_superhost = 't'                         as is_superhost,
    host_has_profile_pic = 't'                      as has_profile_pic,
    host_identity_verified = 't'                    as is_identity_verified,
    host_total_listings_count,
    city,
    neighbourhood,
    latitude,
    longitude,
    room_type,
    -- "Entire apartment" and "Private room in apartment" are both apartments;
    -- the room type is already held in its own column.
    trim(regexp_replace(
        property_type, '^(Entire |Private room in |Shared room in |Room in )', ''
    ))                                              as property_text,
    accommodates,
    bedrooms,
    cast(amenities as json)                         as amenities,
    price                                           as price_local,
    minimum_nights,
    review_scores_rating,
    review_scores_accuracy,
    review_scores_cleanliness,
    review_scores_checkin,
    review_scores_communication,
    review_scores_location,
    review_scores_value,
    instant_bookable = 't'                          as is_instant_bookable
from {{ source('raw', 'listings') }}
