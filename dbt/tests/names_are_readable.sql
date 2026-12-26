-- Catches text decoded with the wrong character set, e.g. "PÃ¨re" for "Père".
select listing_id, name
from {{ ref('stg_listings') }}
where regexp_matches(name, '(Ã|Â|Å|â)[\x{0080}-\x{00BF}\x{0152}-\x{2122}]')
