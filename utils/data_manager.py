import pandas as pd
import streamlit as st
import requests
import io
import re

API_URL_BULK = "http://localhost:5000/upload_bulk"

def load_and_process_files(uploaded_files):
    """
    Loads multiple files, extracts year from filename, and melts them into
    a long format DataFrame (Year, Month, Payer, Amount).
    """
    all_data = []
    
    for file in uploaded_files:
        filename = file.name
        
        # 1. Extract Year from filename (e.g., 'Revenue_2019.csv' -> 2019)
        # Using Regex to find 4 digits
        match = re.search(r'\d{4}', filename)
        if match:
            year = int(match.group(0))
        else:
            st.warning(f"File '{filename}' tidak memiliki tahun di namanya.lewati.")
            continue
            
        try:
            # Load file
            if filename.endswith('.csv'):
                df = pd.read_csv(file)
            else:
                df = pd.read_excel(file)
            
            # Basic validation
            # Expect Payer and Months (Jan..Dec or numeric) or full names
            # Let's standardize column names to title case
            # df.columns = df.columns.str.strip().str.title()
            
            # Check if Payer column exists
            payer_col = None
            for col in df.columns:
                if 'payer' in col.lower() or 'asuransi' in col.lower():
                    payer_col = col
                    break
            
            if not payer_col:
                st.warning(f"File '{filename}' tidak memiliki kolom Payer/Asuransi. Lewati.")
                continue

            # Identify Month columns (Jan, Feb, ..., Dec)
            # We assume columns that are NOT Payer and NOT Total are months
            # Also exclude common metadata like 'No', 'Id'
            exclude_cols = [payer_col, 'Total', 'total', 'Jumlah', 'No']
            month_cols = [c for c in df.columns if c not in exclude_cols]
            
            # Melt / Unpivot
            melted = df.melt(id_vars=[payer_col], value_vars=month_cols, var_name='Month', value_name='Amount')
            
            # Add Year
            melted['Year'] = year
            
            # Renaming for consistency
            melted = melted.rename(columns={payer_col: 'Payer'})
            
            all_data.append(melted)
            
        except Exception as e:
            st.error(f"Error processing {filename}: {e}")

    if all_data:
        final_df = pd.concat(all_data, ignore_index=True)
        return final_df
    else:
        return None

def clean_data(df):
    """
    Cleans the aggregated DataFrame.
    1. Handle Nulls in Amount -> 0
    2. Ensure Amount is numeric
    """
    df['Amount'] = pd.to_numeric(df['Amount'], errors='coerce').fillna(0)
    df = df.dropna(subset=['Payer']) # Ensure Payer is valid
    return df

def send_bulk_data_to_api(df):
    """
    Sends the processed DataFrame to the backend API as JSON.
    """
    # Convert DataFrame to list of dicts
    records = df.to_dict(orient='records')
    payload = {'records': records}
    
    try:
        response = requests.post(API_URL_BULK, json=payload)
        
        if response.status_code == 200:
            return True, response.json().get('message', 'Upload Berhasil')
        else:
            return False, response.json().get('error', 'Gagal backend api')
            
    except requests.exceptions.ConnectionError:
        return False, "Gagal terhubung ke backend."
    except Exception as e:
        return False, str(e)
