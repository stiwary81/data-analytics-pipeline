{{ config(materialized='table') }}

with source_data as (
    select
        transaction_id,
        account_id,
        cast(transaction_ts as timestamp) as transaction_ts,
        upper(trim(transaction_type)) as transaction_type,
        cast(amount as double) as amount,
        security_id,
        description
    from {{ source('bronze', 'raw_transactions') }}
    where business_date = '2024-01-31'::date
),
deduped as (
    select
        transaction_id,
        any_value(account_id) as account_id,
        any_value(transaction_ts) as transaction_ts,
        any_value(transaction_type) as transaction_type,
        any_value(amount) as amount,
        any_value(security_id) as security_id,
        any_value(description) as description
    from source_data
    group by transaction_id
)
select
    t.transaction_id,
    t.account_id,
    t.transaction_ts,
    t.transaction_type,
    t.amount,
    t.security_id,
    t.description,
    (t.amount < 0) as is_negative_amount,
    (upper(coalesce(a.status, '')) = 'CLOSED') as is_closed_account_txn,
    current_timestamp as _loaded_at
from deduped t
left join {{ ref('stg_accounts') }} a
    on t.account_id = a.account_id
