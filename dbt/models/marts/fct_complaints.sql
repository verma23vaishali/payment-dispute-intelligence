-- One row per complaint.
select
    complaint_id,
    md5(company) as company_key,
    md5(product || '|' || issue) as issue_key,
    date_received,
    month,
    state,
    submitted_via,
    company_response,
    is_timely,
    date_diff('day', date_received, date_sent) as days_to_company,
    company_response = 'Closed with monetary relief' as got_monetary_relief
from {{ ref('stg_complaints') }}
