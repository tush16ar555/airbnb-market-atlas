-- No city in the data spans more than two degrees either way.
select city from {{ ref('dim_city') }}
where lat_max - lat_min > 2 or lon_max - lon_min > 2
