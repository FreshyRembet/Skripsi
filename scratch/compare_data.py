import sqlite3
import pandas as pd

def compare_datasets():
    conn = sqlite3.connect('database.db')
    
    # Load data for 2018-2021
    df_old = pd.read_sql_query("SELECT * FROM pendapatan_layanan WHERE year BETWEEN 2018 AND 2021", conn)
    # Load data for 2022
    df_new = pd.read_sql_query("SELECT * FROM pendapatan_layanan WHERE year = 2022", conn)
    
    print("--- Data Comparison: 2018-2021 vs 2022 ---")
    
    # 1. Record Count
    print(f"\nRecord Counts:")
    print(f"2018-2021: {len(df_old)}")
    print(f"2022:      {len(df_new)}")
    
    # 2. Service Types
    old_services = set(df_old['service_type'].unique())
    new_services = set(df_new['service_type'].unique())
    
    print(f"\nService Types:")
    print(f"Only in 2018-2021: {old_services - new_services}")
    print(f"Only in 2022:      {new_services - old_services}")
    print(f"Common:           {old_services & new_services}")
    
    # 3. Payers
    old_payers = set(df_old['payer'].unique())
    new_payers = set(df_new['payer'].unique())
    
    print(f"\nPayers:")
    print(f"Only in 2018-2021: {old_payers - new_payers}")
    print(f"Only in 2022:      {new_payers - old_payers}")
    
    # 4. Monthly Coverage
    print(f"\nMonths available:")
    print(f"2018-2021: {sorted(df_old['month'].unique())}")
    print(f"2022:      {sorted(df_new['month'].unique())}")
    
    # 5. Amount Statistics
    print(f"\nAmount Statistics (Mean):")
    print(f"2018-2021: {df_old['amount'].mean():,.2f}")
    print(f"2022:      {df_new['amount'].mean():,.2f}")
    
    # 6. Check for Nulls or unusual values
    print(f"\nNull Values:")
    print("2018-2021:")
    print(df_old.isnull().sum())
    print("\n2022:")
    print(df_new.isnull().sum())

    conn.close()

if __name__ == "__main__":
    compare_datasets()
