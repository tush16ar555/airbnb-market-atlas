-- The joins in fct_listings must not drop or duplicate a listing.
select s.n as source_rows, f.n as fact_rows
from (select count(*) as n from {{ ref('stg_listings') }}) as s,
     (select count(*) as n from {{ ref('fct_listings') }}) as f
where s.n <> f.n
