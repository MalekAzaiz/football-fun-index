-- Team form orders matches by date. Two matches of one team on one day would have no order.
select team, match_date
from {{ ref('int_team_form') }}
group by team, match_date
having count(*) > 1
