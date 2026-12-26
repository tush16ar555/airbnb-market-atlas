-- A review can appear under two listings (Airbnb merges them), never twice under one.
select listing_id, review_id
from {{ ref('stg_reviews') }}
group by all
having count(*) > 1
