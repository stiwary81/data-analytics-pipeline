
    
    

select
    account_id as unique_field,
    count(*) as n_records

from "warehouse"."main_gold"."dim_accounts"
where account_id is not null
group by account_id
having count(*) > 1


