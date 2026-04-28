{{ config(materialized='table') }}

with source_data as (
    select
        account_id,
        customer_id,
        account_type,
        cast(open_date as date) as open_date,
        upper(trim(status)) as status,
        currency
    from {{ source('bronze', 'raw_accounts') }}
    where business_date = '2024-01-31'::date
)
select
    a.account_id,
    a.customer_id,
    a.account_type,
    a.open_date,
    a.status,
    a.currency,
    (a.status = 'ACTIVE') as is_active,
    current_timestamp as _loaded_at
from source_data a
left join {{ ref('stg_customers') }} c
    on a.customer_id = c.customer_id
