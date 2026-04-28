-- Fail when periodic snapshot balances are not month-end dates.
select
    account_id,
    balance_date,
    ending_balance,
    business_date
from {{ ref('fct_account_balances') }}
where balance_date <> last_day(balance_date)
