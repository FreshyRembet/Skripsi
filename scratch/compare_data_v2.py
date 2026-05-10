import sqlite3
import pandas as pd

def compare_datasets():
    conn = sqlite3.connect('database.db')
    
    # Load data for 2018-2021
    df_old = pd.read_sql_query("SELECT * FROM pendapatan_layanan WHERE year BETWEEN 2018 AND 2021", conn)
    # Load data for 2022
    df_new = pd.read_sql_query("SELECT * FROM pendapatan_layanan WHERE year = 2022", conn)
    
    print("--- Detailed Comparison ---")
    
    print(f"\nTotal Records:")
    print(f"2018-2021: {len(df_old)}")
    print(f"2022:      {len(df_new)}")
    
    print(f"\nNull Value Counts:")
    print("2018-2021:")
    print(df_old.isnull().sum())
    print("\n2022:")
    print(df_new.isnull().sum())
    
    print(f"\nUnique Service Types:")
    print(f"2018-2021: {df_old['service_type'].unique()[:10]}... (Total: {df_old['service_type'].nunique()})")
    print(f"2022:      {df_new['service_type'].unique()} (Total: {df_new['service_type'].nunique()})")
    
    print(f"\nUnique Months:")
    print(f"2018-2021: {df_old['month'].unique()}")
    print(f"2022:      {df_new['month'].unique()}")
    
    # Check Payers overlap
    old_payers = set(df_old['payer'].dropna().unique())
    new_payers = set(df_new['payer'].dropna().unique())
    print(f"\nPayers Count:")
    print(f"2018-2021: {len(old_payers)}")
    print(f"2022:      {len(new_payers)}")
    print(f"Payers only in 2022: {len(new_payers - old_payers)}")
    print(f"Payers only in 2018-2021: {len(old_payers - new_payers)}")

    conn.close()

if __name__ == "__main__":
    compare_datasets()
