-- Fail if any transaction amount is exactly zero.
select
    transaction_id,
    account_id,
    transaction_ts,
    amount,
    business_date
from {{ ref('fct_transactions') }}
where amount = 0
