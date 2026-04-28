
    
    

with all_values as (

    select
        is_valid_email as value_field,
        count(*) as n_records

    from "warehouse"."main_silver"."stg_customers"
    group by is_valid_email

)

select *
from all_values
where value_field not in (
    true,false
)


