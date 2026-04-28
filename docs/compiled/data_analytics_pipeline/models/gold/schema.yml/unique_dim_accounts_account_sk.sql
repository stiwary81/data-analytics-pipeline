
    
    

select
    account_sk as unique_field,
    count(*) as n_records

from "warehouse"."main_gold"."dim_accounts"
where account_sk is not null
group by account_sk
having count(*) > 1


