import streamlit as st
import pandas as pd
import requests
import re
import os

# Unified Flask endpoint
API_UPLOAD_URL = "http://127.0.0.1:5000/upload_bulk"
API_RESET_URL = "http://127.0.0.1:5000/api/reset_db"

CACHE_DIR = ".data_cache"
CACHE_FILE = os.path.join(CACHE_DIR, "current_data.parquet")
os.makedirs(CACHE_DIR, exist_ok=True)


# ---------------------------
# Helpers
# ---------------------------
MONTH_COLS = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus",
             "September", "Oktober", "November", "Desember"]

SERVICE_COLS = ["Emergency", "Health Checkup", "Inpatient", "Outpatient"]


def detect_year_from_filename(filename: str):
    m = re.search(r"(20\d{2})", filename)
    return int(m.group(1)) if m else None


def read_file_to_df(file):
    # Support xlsx and csv
    name = file.name.lower()
    if name.endswith(".csv"):
        return pd.read_csv(file)
    return pd.read_excel(file)


def process_file_local(file, year: int):
    """
    Convert file to list-of-dicts that match backend:
      - Service format (2018–2021): Year, Payer, Service_Type, Amount
      - Month format (2022):       Year, Payer, Month, Amount
    """
    df = read_file_to_df(file)

    # Normalize column names
    df.columns = [str(c).strip() for c in df.columns]

    # Find payer column (case-insensitive)
    payer_col = None
    for c in df.columns:
        if str(c).strip().lower() == "payer":
            payer_col = c
            break
    if payer_col is None:
        raise ValueError("Kolom 'Payer' tidak ditemukan.")

    # Detect service/month columns
    service_found = [c for c in SERVICE_COLS if c in df.columns]
    month_found = [c for c in MONTH_COLS if c in df.columns]

    if service_found and month_found:
        # Rare case: file has both; prioritize service
        month_found = []

    if service_found:
        # 2018–2021 style (per layanan)
        melted = df.melt(
            id_vars=[payer_col],
            value_vars=service_found,
            var_name="Service_Type",
            value_name="Amount"
        )
        melted.rename(columns={payer_col: "Payer"}, inplace=True)
        melted["Year"] = int(year)

        # Clean amount
        melted["Amount"] = pd.to_numeric(melted["Amount"], errors="coerce").fillna(0)
        melted = melted[melted["Amount"] != 0]

        # Output records
        return melted[["Year", "Payer", "Service_Type", "Amount"]].to_dict(orient="records"), "Layanan"

    if month_found:
        # 2022 style (per bulan)
        melted = df.melt(
            id_vars=[payer_col],
            value_vars=month_found,
            var_name="Month",
            value_name="Amount"
        )
        melted.rename(columns={payer_col: "Payer"}, inplace=True)
        melted["Year"] = int(year)

        # Clean amount
        melted["Amount"] = pd.to_numeric(melted["Amount"], errors="coerce").fillna(0)
        melted = melted[melted["Amount"] != 0]

        return melted[["Year", "Payer", "Month", "Amount"]].to_dict(orient="records"), "Bulanan"

    raise ValueError(
        "Format file tidak dikenali. Harus punya kolom layanan "
        "(Emergency, Health Checkup, Inpatient, Outpatient) "
        "atau kolom bulan (Januari–Desember)."
    )


# ---------------------------
# UI Page
# ---------------------------
def show_upload_page():
    st.markdown("""
    <div style='background-color: rgba(30, 41, 59, 0.6); padding: 15px; border-radius: 10px; border-left: 5px solid #00E5FF; color: #F8FAFC;'>
        <strong style='color: #00E5FF;'>Panduan Upload Multi-Struktur:</strong>
        <ul style='margin-bottom: 0;'>
            <li><strong>Data 2018-2021:</strong> format per <em>layanan</em> (Emergency, Inpatient, dll).</li>
            <li><strong>Data 2022:</strong> format per <em>bulan</em> (Januari, Februari, dst).</li>
            <li>Sistem akan menyinkronkan data secara otomatis ke SQLite.</li>
        </ul>
    </div>
    <br>
    """, unsafe_allow_html=True)

    # Reset button
    col1, col2 = st.columns([4, 1])
    with col2:
        if st.button("🗑️ RESET / HAPUS DATA", type="secondary"):
            try:
                res = requests.post(API_RESET_URL, timeout=15)
                if os.path.exists(CACHE_FILE):
                    os.remove(CACHE_FILE)
                st.session_state.pop("data", None)

                if res.status_code == 200:
                    st.success("Data berhasil dihapus dari Database & Cache!")
                else:
                    st.warning("Cache dihapus, tapi gagal menghapus DB: " + res.text)
                st.rerun()
            except Exception as e:
                st.error(f"Gagal menghapus: {e}")

    uploaded_files = st.file_uploader(
        "Drop file Excel/CSV di sini",
        type=["csv", "xlsx"],
        accept_multiple_files=True
    )

    if not uploaded_files:
        return

    # Optional: year input override (if filename doesn't contain year)
    st.caption("Tip: Jika nama file mengandung tahun (mis. 2018), sistem akan otomatis mendeteksi. Jika tidak, isi tahun manual.")
    default_year = 2022
    year_override = st.number_input("Tahun manual (dipakai jika tahun tidak terdeteksi dari nama file)", min_value=2000, max_value=2100, value=default_year)

    all_records = []
    summary_rows = []
    errors = []

    for f in uploaded_files:
        try:
            auto_year = detect_year_from_filename(f.name)
            year = auto_year if auto_year is not None else int(year_override)

            records, dtype = process_file_local(f, year)

            # Build summary for UI
            total_amount = sum(float(r.get("Amount", 0) or 0) for r in records)
            summary_rows.append({
                "Nama File": f.name,
                "Tahun": year,
                "Tipe": dtype,
                "Jumlah Record": len(records),
                "Total Amount": f"Rp {total_amount:,.0f}"
            })

            all_records.extend(records)

        except Exception as e:
            errors.append(f"❌ {f.name}: {e}")

    if summary_rows:
        st.subheader("Ringkasan File")
        st.table(pd.DataFrame(summary_rows))

    if errors:
        for e in errors:
            st.error(e)

    if not all_records:
        st.warning("Tidak ada data valid untuk diproses.")
        return

    # Save button
    col_spacer, col_btn, col_spacer2 = st.columns([1, 2, 1])
    with col_btn:
        if st.button("🚀 PROCESS & SAVE TO DATABASE", type="primary", use_container_width=True):
            with st.spinner("Menyimpan ke SQLite..."):
                try:
                    # Cache (optional)
                    try:
                        df_cache = pd.DataFrame(all_records)
                        df_cache.to_parquet(CACHE_FILE)
                        st.session_state["data"] = df_cache
                    except Exception as ce:
                        st.warning(f"Gagal menyimpan cache: {ce}")

                    payload = {"records": all_records}
                    response = requests.post(API_UPLOAD_URL, json=payload, timeout=60)

                    if response.status_code == 200:
                        st.success("✅ BERHASIL! Data tersimpan di SQLite.")
                        st.balloons()
                    else:
                        st.error(f"Gagal API: {response.text}")

                except Exception as e:
                    st.error(f"Error Koneksi: {e}")