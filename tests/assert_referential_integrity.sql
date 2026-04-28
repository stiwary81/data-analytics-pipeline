-- Fail when facts have unresolved foreign keys while business keys exist.
with txn_fk_issues as (
    select
        'fct_transactions' as fact_table,
        transaction_id as record_id,
        account_id,
        customer_id,
        date_sk,
        account_sk,
        customer_sk
    from {{ ref('fct_transactions') }}
    where (account_id is not null and account_sk is null)
       or (customer_id is not null and customer_sk is null)
       or date_sk is null
),
bal_fk_issues as (
    select
        'fct_account_balances' as fact_table,
        account_id || '|' || cast(balance_date as varchar) as record_id,
        account_id,
        customer_id,
        date_sk,
        account_sk,
        customer_sk
    from {{ ref('fct_account_balances') }}
    where (account_id is not null and account_sk is null)
       or (customer_id is not null and customer_sk is null)
       or date_sk is null
)
select * from txn_fk_issues
union all
select * from bal_fk_issues
