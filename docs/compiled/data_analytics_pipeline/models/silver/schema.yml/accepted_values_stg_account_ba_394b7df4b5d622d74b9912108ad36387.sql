
    
    

with all_values as (

    select
        is_zero_balance as value_field,
        count(*) as n_records

    from "warehouse"."main_silver"."stg_account_balances"
    group by is_zero_balance

)

select *
from all_values
where value_field not in (
    true,false
)


