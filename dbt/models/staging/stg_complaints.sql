select
    complaint_id,
    date_received,
    date_sent,
    cast(date_trunc('month', date_received) as date) as month,
    product,
    sub_product,
    issue,
    sub_issue,
    company,
    state,
    submitted_via,
    company_response,
    lower(timely_response) = 'yes' as is_timely,
    narrative,
    text_hash
from {{ source('silver', 'complaints') }}
