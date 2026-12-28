select
    md5(company) as company_key,
    company,
    min(date_received) as first_complaint_date
from {{ ref('stg_complaints') }}
group by company
