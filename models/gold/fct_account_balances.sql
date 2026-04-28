-- Grain: one row per account per balance_date.
-- Type: periodic snapshot fact table.
-- Source: silver.stg_account_balances with dimensional lookups.
-- Design decisions: incremental merge by account_id+balance_date and date spine join
-- for star-schema analytics while preserving all source balances via left joins.
-- Periodic Snapshot Fact: stores actual month-end
-- balances only. next_balance_date enables range
-- queries without forward-fill avoiding 30x storage
-- inflation. Production would pre-compute
-- next_balance_date incrementally.
{{ config(
    materialized='incremental',
    unique_key=['account_id', 'balance_date'],
    incremental_strategy='merge'
) }}

{% set business_date = '2024-01-31' %}

with src as (
    select *
    from {{ ref('stg_account_balances') }}
),
accounts as (
    select account_id, account_sk, customer_id, customer_sk
    from {{ ref('dim_accounts') }}
    where is_current = true
),
customers as (
    select customer_id, customer_sk
    from {{ ref('dim_customers') }}
    where is_current = true
),
base as (
    select
        a.account_sk,
        coalesce(a.customer_sk, c.customer_sk) as customer_sk,
        cast(strftime(s.balance_date, '%Y%m%d') as integer) as date_sk,
        s.account_id,
        coalesce(a.customer_id, c.customer_id) as customer_id,
        s.balance_date,
        s.ending_balance,
        s.is_zero_balance,
        true as is_actual_balance,
        s.balance_date as balance_as_of_date,
        lead(s.balance_date) over (
            partition by s.account_id
            order by s.balance_date
        ) as next_balance_date,
        date_diff(
            'day',
            s.balance_date,
            lead(s.balance_date) over (
                partition by s.account_id
                order by s.balance_date
            )
        ) as days_until_next_balance,
        '{{ business_date }}'::date as business_date,
        s._loaded_at
    from src s
    left join accounts a
        on s.account_id = a.account_id
    left join customers c
        on coalesce(a.customer_id, '') = c.customer_id
)
select
    b.account_sk,
    b.customer_sk,
    d.date_sk,
    b.account_id,
    b.customer_id,
    b.balance_date,
    b.ending_balance,
    b.is_zero_balance,
    b.is_actual_balance,
    b.balance_as_of_date,
    b.next_balance_date,
    b.days_until_next_balance,
    b.business_date,
    b._loaded_at
from base b
left join {{ ref('dim_date') }} d
    on b.date_sk = d.date_sk
