import pandas as pd

regions=["North","South","East","West"]
medicines=["Paracetamol","Amoxicillin","Cetirizine","Ibuprofen"]
categories=["Pain Relief","Antibiotics","Allergy","Pain Relief"]
suppliers=["MedLife","HealthCare Ltd","PharmaPlus","MediSource"]
costs=[5,12,8,10]

records=[]

for i in range(36):
    records.append({
        "transaction_id":f"TXN{i+1:03d}",
        "date":f"2026-12-{(i%14)+ 1:02d}",
        "region":regions[i%4],
        "medicine": medicines[i%4],
        "category": categories[i%4],
        "stock_quantity": 20+(i*7) % 150,
         "reorder_level": 30+(i*3) % 60,
         "unit_cost_inr":costs[i%4],
         "supplier": suppliers[i%4] 
    })
raw_df=pd.DataFrame(records)

raw_df.loc[2,"stock_quantity"]=None
raw_df.loc[5,"supplier"]=None
raw_df.loc[8,"unit_cost_inr"]=None
raw_df.loc[11,"region"]=None
raw_df.loc[14,"reorder_level"]=None
raw_df.loc[17,"medicine"]=None
raw_df.loc[20,"date"]=None

raw_df=pd.concat(
    [raw_df,raw_df.iloc[[2,7,12,20]]],
    ignore_index=True
)

raw_df.to_csv("raw_inventory.csv",index=False)

print("Raw inventory dataset created.")
print("Raw dataset shape:",raw_df.shape)
print("\nMissing values before cleaning:")
print(raw_df.isnull().sum())
print("\nDuplicate records before cleaning:",raw_df.duplicated().sum())

clean_df=raw_df.drop_duplicates().copy()

numeric_columns=["stock_quantity","reorder_level","unit_cost_inr"]

for column in numeric_columns:
    clean_df[column]=clean_df[column].fillna(clean_df[column].median())

text_columns=["date","region","medicine","category","supplier"]

for column in text_columns:
    clean_df[column]=clean_df[column].fillna(clean_df[column].mode()[0])

clean_df.to_csv("client_inventory_export.csv",index=False)

print("\nCleaning completed.")
print("Cleaned dataset shape:",clean_df.shape)
print("\nMissing values after clenning:")
print(clean_df.isnull().sum())
print("\nDuplicate records after cleaning:",clean_df.duplicated().sum())
print("\nCleaned inventory preview:")
print(clean_df.head())