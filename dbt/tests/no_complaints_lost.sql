-- The company mart must account for every complaint in staging.
select staged.n as staged, mart.n as in_mart
from (select count(*) as n from {{ ref('stg_complaints') }}) staged
cross join (select sum(complaints) as n from {{ ref('mart_company_monthly') }}) mart
where staged.n <> mart.n
