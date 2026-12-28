select distinct
    md5(product || '|' || issue) as issue_key,
    product,
    issue
from {{ ref('stg_complaints') }}
