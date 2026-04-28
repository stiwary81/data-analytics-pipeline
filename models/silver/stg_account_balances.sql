{{ config(materialized='table') }}

with source_data as (
    select
        account_id,
        coalesce(
            try_strptime(cast(balance_date as varchar), '%Y-%m-%d'),
            try_strptime(cast(balance_date as varchar), '%Y/%m/%d')
        )::date as balance_date,
        cast(ending_balance as double) as ending_balance
    from {{ source('bronze', 'raw_account_balances') }}
    where business_date = '2024-01-31'::date
),
deduped as (
    select
        *,
        row_number() over (
            partition by account_id, balance_date
            order by account_id
        ) as rn
    from source_data
)
select
    account_id,
    balance_date,
    ending_balance,
    (ending_balance = 0) as is_zero_balance,
    current_timestamp as _loaded_at
from deduped
where rn = 1
