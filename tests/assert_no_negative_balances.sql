-- Fail if any account balance is negative.
select
    account_id,
    balance_date,
    ending_balance,
    business_date
from {{ ref('fct_account_balances') }}
where ending_balance < 0
