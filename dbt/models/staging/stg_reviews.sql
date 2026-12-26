select
    listing_id,
    review_id,
    reviewer_id,
    cast(date as date) as review_date
from {{ source('raw', 'reviews') }}
