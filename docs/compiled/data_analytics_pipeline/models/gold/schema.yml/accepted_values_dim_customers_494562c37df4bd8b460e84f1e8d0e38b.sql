
    
    

with all_values as (

    select
        segment as value_field,
        count(*) as n_records

    from "warehouse"."main_gold"."dim_customers"
    group by segment

)

select *
from all_values
where value_field not in (
    'RETAIL','HIGHNETWORTH','INSTITUTIONAL'
)


