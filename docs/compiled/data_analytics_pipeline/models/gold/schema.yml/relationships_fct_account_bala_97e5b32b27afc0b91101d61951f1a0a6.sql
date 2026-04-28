
    
    

with child as (
    select account_sk as from_field
    from (select * from "warehouse"."main_gold"."fct_account_balances" where account_sk is not null) dbt_subquery
    where account_sk is not null
),

parent as (
    select account_sk as to_field
    from "warehouse"."main_gold"."dim_accounts"
)

select
    from_field

from child
left join parent
    on child.from_field = parent.to_field

where parent.to_field is null


