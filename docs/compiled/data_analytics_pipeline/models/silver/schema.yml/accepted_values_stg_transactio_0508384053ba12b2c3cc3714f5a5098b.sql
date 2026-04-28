
    
    

with all_values as (

    select
        is_negative_amount as value_field,
        count(*) as n_records

    from "warehouse"."main_silver"."stg_transactions"
    group by is_negative_amount

)

select *
from all_values
where value_field not in (
    true,false
)


