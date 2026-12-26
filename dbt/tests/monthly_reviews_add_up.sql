-- Rolling reviews up to months must not lose any.
select s.n as source_reviews, f.n as monthly_reviews
from (select count(*) as n from {{ ref('stg_reviews') }}) as s,
     (select sum(reviews) as n from {{ ref('fct_reviews_monthly') }}) as f
where s.n <> f.n
