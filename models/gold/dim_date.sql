-- Grain: one row per calendar date from 2023-01-01 to 2026-12-31.
-- Type: dimension table.
-- Source: generated date series in DuckDB (no upstream transactional source).
-- Design decisions: integer YYYYMMDD surrogate key and rich calendar attributes
-- to simplify analytic rollups across facts.
{{ config(materialized='table') }}

with date_spine as (
    select
        unnest(generate_series(
            date '2023-01-01',
            date '2026-12-31',
            interval '1 day'
        )) as full_date
)
select
    cast(strftime(full_date, '%Y%m%d') as integer) as date_sk,
    full_date,
    extract(year from full_date)::integer as year,
    extract(quarter from full_date)::integer as quarter,
    'Q' || cast(extract(quarter from full_date) as varchar) as quarter_name,
    extract(month from full_date)::integer as month,
    strftime(full_date, '%B') as month_name,
    strftime(full_date, '%b') as month_short,
    extract(week from full_date)::integer as week_of_year,
    extract(isodow from full_date)::integer as day_of_week,
    strftime(full_date, '%A') as day_name,
    (extract(isodow from full_date) in (6, 7)) as is_weekend,
    (full_date = last_day(full_date)) as is_month_end,
    (
        full_date =
        (
            date_trunc('quarter', full_date)
            + interval '3 month'
            - interval '1 day'
        )::date
    ) as is_quarter_end,
    (extract(month from full_date) = 12 and extract(day from full_date) = 31) as is_year_end
from date_spine
