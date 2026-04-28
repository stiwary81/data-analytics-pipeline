
    
    

with all_values as (

    select
        is_current as value_field,
        count(*) as n_records

    from "warehouse"."main_gold"."dim_customers"
    group by is_current

)

select *
from all_values
where value_field not in (
    true,false
)


