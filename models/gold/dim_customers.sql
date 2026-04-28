-- Grain: one row per customer per version.
-- Type: SCD Type 2 dimension table.
-- Source: silver.stg_customers.
-- Design decisions: current snapshot only, synthetic SCD2 attributes populated,
-- and surrogate key derived via MD5 for deterministic reproducibility.
-- SCD2 Design: Production would use dbt snapshots
-- with MERGE strategy to track segment/email changes.
-- Surrogate key would use integer sequence
-- instead of MD5 for join performance.
{{ config(materialized='table') }}

with src as (
    select *
    from {{ ref('stg_customers') }}
)
select
    md5(coalesce(customer_id, '') || coalesce(cast(created_at as varchar), '')) as customer_sk,
    customer_id,
    first_name,
    last_name,
    first_name || ' ' || last_name as full_name,
    email,
    is_valid_email,
    upper(replace(replace(trim(segment), ' ', ''), '_', '')) as segment,
    date_of_birth,
    date_diff('year', date_of_birth, current_date) as age,
    created_at as effective_from,
    cast(null as timestamp) as effective_to,
    true as is_current,
    1 as record_version,
    _loaded_at
from src
