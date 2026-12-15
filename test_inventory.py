import pandas as pd
 
raw_df=pd.read_csv("raw_inventory.csv")
clean_df=pd.read_csv("client_inventory_export.csv")

assert len(raw_df)==40,"Raw dataset should contain 40 records"

assert raw_df.duplicated().sum()==4,"Expected 4 duplicate records"

assert len(clean_df)==36,"Cleaned dataset should contain 36 records"

assert clean_df.isnull().sum().sum()==0,"Missing values found"

assert clean_df.duplicated().sum()==0,"Duplicate values found"

assert clean_df["transaction_id"].is_unique,"Duplicate transaction IDs found"

assert (clean_df["stock_quantity"]>=0).all(),"Negative stock quantity  found"

assert (clean_df["unit_cost_inr"] >0).all(),"Invalid unit cost  found"

print("All 8 inventory data integrity tests passed!")