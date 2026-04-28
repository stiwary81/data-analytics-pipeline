{{ config(materialized='table') }}

with source_data as (
    select
        customer_id,
        first_name,
        last_name,
        coalesce(nullif(trim(email), ''), 'unknown@missing.com') as email,
        case
            when upper(replace(replace(trim(segment), ' ', ''), '_', '')) in ('HIGHNETWORTH', 'HIGH-NET-WORTH')
                then 'HIGHNETWORTH'
            when upper(replace(replace(trim(segment), ' ', ''), '_', '')) = 'INSTITUTIONAL'
                then 'INSTITUTIONAL'
            when upper(replace(replace(trim(segment), ' ', ''), '_', '')) = 'RETAIL'
                then 'RETAIL'
            else upper(replace(replace(trim(segment), ' ', ''), '_', ''))
        end as segment,
        date_of_birth,
        created_at as created_at_raw
    from {{ source('bronze', 'raw_customers') }}
    where business_date = '2024-01-31'::date
),
deduped as (
    select
        customer_id,
        first_name,
        last_name,
        email,
        segment,
        date_of_birth,
        created_at_raw,
        row_number() over (
            partition by customer_id
            order by created_at_raw desc nulls last
        ) as rn
    from source_data
)
select
    customer_id,
    first_name,
    last_name,
    coalesce(nullif(trim(email), ''), 'unknown@missing.com') as email,
    upper(replace(replace(trim(segment), ' ', ''), '_', '')) as segment,
    date_of_birth,
    cast(created_at_raw as timestamp) as created_at,
    coalesce(
        (
            coalesce(nullif(trim(email), ''), 'unknown@missing.com') like '%@%'
            and coalesce(nullif(trim(email), ''), 'unknown@missing.com') like '%.%'
        ),
        false
    ) as is_valid_email,
    current_timestamp as _loaded_at
from deduped
where rn = 1
