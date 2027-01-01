-- The dashboard shows one date
select count(*) as row_count
from {{ ref('fct_last_data_run') }}
having count(*) != 1
