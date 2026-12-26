-- Grain: one row per listing per month with at least one review.
select
    listing_id,
    cast(date_trunc('month', review_date) as date) as review_month,
    count(*)                                       as reviews
from {{ ref('stg_reviews') }}
group by all
