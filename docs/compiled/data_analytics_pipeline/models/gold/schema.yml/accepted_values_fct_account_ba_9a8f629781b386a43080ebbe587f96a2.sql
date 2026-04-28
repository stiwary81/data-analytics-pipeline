
    
    

with all_values as (

    select
        is_actual_balance as value_field,
        count(*) as n_records

    from "warehouse"."main_gold"."fct_account_balances"
    group by is_actual_balance

)

select *
from all_values
where value_field not in (
    true,false
)


