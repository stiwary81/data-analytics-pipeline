-- Fail if any transaction amount is exactly zero.
select
    transaction_id,
    account_id,
    transaction_ts,
    amount,
    business_date
from "warehouse"."main_gold"."fct_transactions"
where amount = 0