-- Fail if any account balance is negative.
select
    account_id,
    balance_date,
    ending_balance,
    business_date
from "warehouse"."main_gold"."fct_account_balances"
where ending_balance < 0