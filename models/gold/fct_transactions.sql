-- Grain: one row per transaction.
-- Type: transactional fact table.
-- Source: silver.stg_transactions with dimensional lookups.
-- Design decisions: incremental merge by transaction_id+business_date and left joins
-- to dimensions to avoid dropping facts when dimensions are late arriving.
{{ config(
    materialized='incremental',
    unique_key=['transaction_id', 'business_date'],
    incremental_strategy='merge'
) }}

{% set business_date = '2024-01-31' %}

with src as (
    select *
    from {{ ref('stg_transactions') }}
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
        s.transaction_id,
        a.account_sk,
        coalesce(a.customer_sk, c.customer_sk) as customer_sk,
        cast(strftime(cast(s.transaction_ts as date), '%Y%m%d') as integer) as date_sk,
        s.account_id,
        coalesce(a.customer_id, c.customer_id) as customer_id,
        s.transaction_ts,
        cast(s.transaction_ts as date) as transaction_date,
        s.transaction_type,
        s.amount,
        abs(s.amount) as amount_abs,
        s.security_id,
        s.description,
        s.is_negative_amount,
        s.is_closed_account_txn,
        (s.amount < 0) as is_debit,
        (s.amount > 0) as is_credit,
        '{{ business_date }}'::date as business_date,
        s._loaded_at
    from src s
    left join accounts a
        on s.account_id = a.account_id
    left join customers c
        on coalesce(a.customer_id, '') = c.customer_id
)
select
    b.transaction_id,
    b.account_sk,
    b.customer_sk,
    d.date_sk,
    b.account_id,
    b.customer_id,
    b.transaction_ts,
    b.transaction_date,
    b.transaction_type,
    b.amount,
    b.amount_abs,
    b.security_id,
    b.description,
    b.is_negative_amount,
    b.is_closed_account_txn,
    b.is_debit,
    b.is_credit,
    b.business_date,
    b._loaded_at
from base b
left join {{ ref('dim_date') }} d
    on b.date_sk = d.date_sk
