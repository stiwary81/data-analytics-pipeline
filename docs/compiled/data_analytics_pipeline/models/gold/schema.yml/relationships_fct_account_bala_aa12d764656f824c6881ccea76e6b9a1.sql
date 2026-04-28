
    
    

with child as (
    select date_sk as from_field
    from "warehouse"."main_gold"."fct_account_balances"
    where date_sk is not null
),

parent as (
    select date_sk as to_field
    from "warehouse"."main_gold"."dim_date"
)

select
    from_field

from child
left join parent
    on child.from_field = parent.to_field

where parent.to_field is null


