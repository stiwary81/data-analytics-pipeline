
    
    

with all_values as (

    select
        is_active as value_field,
        count(*) as n_records

    from "warehouse"."main_silver"."stg_accounts"
    group by is_active

)

select *
from all_values
where value_field not in (
    true,false
)


