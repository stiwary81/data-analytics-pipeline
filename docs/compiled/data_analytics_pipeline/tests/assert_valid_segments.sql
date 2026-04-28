-- Fail when customer segment is not in approved list.
select
    customer_id,
    segment,
    is_current
from "warehouse"."main_gold"."dim_customers"
where segment not in ('RETAIL', 'HIGHNETWORTH', 'INSTITUTIONAL')