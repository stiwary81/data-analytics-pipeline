-- Grain: one row per account per version.
-- Type: SCD Type 2 dimension table.
-- Source: silver.stg_accounts joined to gold.dim_customers (current rows).
-- Design decisions: deterministic MD5 surrogate key and current-state SCD2 fields.
{{ config(materialized='table') }}

with src as (
    select *
    from {{ ref('stg_accounts') }}
),
current_customers as (
    select customer_id, customer_sk
    from {{ ref('dim_customers') }}
    where is_current = true
)
select
    md5(coalesce(s.account_id, '') || coalesce(cast(s.open_date as varchar), '')) as account_sk,
    s.account_id,
    s.customer_id,
    c.customer_sk,
    s.account_type,
    s.open_date,
    s.status,
    s.is_active,
    s.currency,
    cast(s.open_date as timestamp) as effective_from,
    cast(null as timestamp) as effective_to,
    true as is_current,
    1 as record_version,
    s._loaded_at
from src s
left join current_customers c
    on s.customer_id = c.customer_id
