-- One row per company and month. In-progress cases are left out of the relief rate.
select
    f.month,
    c.company,
    count(*) as complaints,
    round(avg(case when f.is_timely then 1.0 else 0.0 end), 4) as timely_rate,
    round(avg(case when f.company_response = 'In progress' then null
                   when f.got_monetary_relief then 1.0 else 0.0 end), 4) as monetary_relief_rate,
    rank() over (partition by f.month order by count(*) desc) as volume_rank
from {{ ref('fct_complaints') }} f
join {{ ref('dim_company') }} c using (company_key)
group by f.month, c.company
