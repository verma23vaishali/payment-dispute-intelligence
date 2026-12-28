-- One row per product, issue and month, with the change from that issue's previous month.
with monthly as (
    select f.month, i.product, i.issue, count(*) as complaints
    from {{ ref('fct_complaints') }} f
    join {{ ref('dim_issue') }} i using (issue_key)
    group by f.month, i.product, i.issue
)
select
    *,
    complaints - lag(complaints) over (partition by product, issue order by month)
        as change_from_previous
from monthly
