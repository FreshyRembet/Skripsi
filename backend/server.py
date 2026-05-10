import os
import sqlite3
import pandas as pd
import json
import re
import requests
import hashlib
from flask import Flask, request, jsonify
from flask_cors import CORS
try:
    from backend.config import Config
except ImportError:
    from config import Config
import numpy as np
from flask.json.provider import DefaultJSONProvider

# ==========================================
# 1. JSON SERIALIZATION FIX (Numpy Support)
# ==========================================
class UpdatedJSONProvider(DefaultJSONProvider):
    def default(self, obj):
        if isinstance(obj, (np.integer, np.int64, np.int32)):
            return int(obj)
        if isinstance(obj, (np.floating, np.float64, np.float32)):
            return float(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        return super().default(obj)

app = Flask(__name__)
app.json = UpdatedJSONProvider(app)
CORS(app, resources={r"/*": {"origins": Config.ALLOWED_ORIGINS}})

# ==========================================
# 2. DATABASE HELPERS
# ==========================================
def get_db_connection():
    try:
        conn = sqlite3.connect(Config.SQLITE_DB_PATH, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn
    except Exception as e:
        print(f"DB Connection Error: {e}")
        return None

def init_db():
    conn = get_db_connection()
    if not conn: return
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pendapatan_layanan (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            month TEXT,
            service_type TEXT,
            payer TEXT NOT NULL,
            amount REAL NOT NULL,
            batch_id TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def fetch_summary_for_prompt(filters=None):
    try:
        conn = get_db_connection()
        if not conn: return None
        where_clauses = []
        params = []
        if filters:
            if filters.get("year"):
                years = filters["year"]
                if isinstance(years, list) and years:
                    placeholders = ", ".join(["?"] * len(years))
                    where_clauses.append(f"year IN ({placeholders})")
                    params.extend([int(y) for y in years])
                elif str(years) != "Semua Tahun":
                    where_clauses.append("year = ?")
                    params.append(int(years))
            if filters.get("payers"):
                placeholders = ", ".join(["?"] * len(filters["payers"]))
                where_clauses.append(f"payer IN ({placeholders})")
                params.extend(filters["payers"])
            if filters.get("categories"):
                placeholders = ", ".join(["?"] * len(filters["categories"]))
                where_clauses.append(f"COALESCE(month, service_type) IN ({placeholders})")
                params.extend(filters["categories"])

        where_sql = "WHERE " + " AND ".join(where_clauses) if where_clauses else ""
        query = f"SELECT year, COALESCE(month, service_type) AS category, payer, SUM(amount) AS total FROM pendapatan_layanan {where_sql} GROUP BY year, category, payer"
        df = pd.read_sql(query, conn, params=params)
        conn.close()

        if df.empty: return {"grand_total": 0, "total_payers": 0, "yearly_totals": [], "category_totals": [], "payer_totals": []}

        grand_total = float(df["total"].sum())
        total_payers = int(df["payer"].nunique())
        df_yearly = df.groupby("year")["total"].sum().reset_index().sort_values("year")
        df_category = df.groupby("category")["total"].sum().reset_index().sort_values("total", ascending=False)
        df_payer_agg = df.groupby("payer")["total"].sum().reset_index().sort_values("total", ascending=False)

        def safe_to_dict(df_in): return json.loads(df_in.to_json(orient="records"))

        return {
            "grand_total": grand_total,
            "total_payers": total_payers,
            "yearly_totals": safe_to_dict(df_yearly),
            "category_totals": safe_to_dict(df_category),
            "payer_totals": safe_to_dict(df_payer_agg.head(10)),
            "filtered_year": filters.get("year") if filters and filters.get("year") != "Semua Tahun" else None
        }
    except Exception as e:
        print(f"Error summary: {e}")
        return None

# ==========================================
# 3. AI PROMPT ENGINE
# ==========================================
def build_prompt(user_question, summary_data, history=None):
    if not summary_data or summary_data.get("grand_total", 0) == 0:
        return "Database kosong. Jawab: 'Silakan upload data terlebih dahulu.'"

    category_totals = summary_data.get("category_totals", [])
    payer_totals = summary_data.get("payer_totals", [])
    available_years = [int(y["year"]) for y in summary_data.get("yearly_totals", [])]
    
    service_cats = [item for item in category_totals if item['category'] in ['Emergency', 'Health Checkup', 'Inpatient', 'Outpatient']]
    month_order = ['Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni', 'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember']
    month_cats = [item for item in category_totals if item['category'] in month_order]
    month_cats.sort(key=lambda x: month_order.index(x['category']))

    active_year = f"TAHUN {summary_data['filtered_year']}" if summary_data.get('filtered_year') else "SEMUA TAHUN"
    
    history_text = ""
    if history:
        for msg in history:
            role = "User" if msg['role'] == 'user' else "AI"
            history_text += f"{role}: {msg['content']}\n"

    context_lines = [
        "### KONTEKS DATA RUMAH SAKIT (FAKTA ABSOLUT):",
        f"**[FOKUS TAHUN SAAT INI: {active_year}]**",
        f"- TOTAL REVENUE: Rp {summary_data['grand_total']:,.0f}",
        f"- JUMLAH PAYER AKTIF: {summary_data['total_payers']}",
        f"- PERIODE TERSEDIA: {', '.join(map(str, available_years))}",
        "",
    ]

    if service_cats:
        context_lines.append("\n### TABEL PENDAPATAN PER LAYANAN (HANYA 2018-2021):")
        context_lines.append("| Jenis Layanan | Total Pendapatan |")
        context_lines.append("|---------------|------------------|")
        for item in service_cats: context_lines.append(f"| {item['category']} | Rp {float(item['total']):,.0f} |")

    if month_cats:
        context_lines.append(f"\n### TABEL PENDAPATAN PER BULAN ({active_year}):")
        context_lines.append("| Bulan | Total Pendapatan |")
        context_lines.append("|-------|------------------|")
        for item in month_cats: context_lines.append(f"| {item['category']} | Rp {float(item['total']):,.0f} |")

    context_lines.append(f"\n### TOP 10 PAYER:")
    context_lines.append("| Nama Payer | Total Pendapatan |")
    context_lines.append("|------------|------------------|")
    for item in payer_totals: context_lines.append(f"| {item['payer']} | Rp {float(item['total']):,.0f} |")

    context_lines.append("\n### ATURAN DATA (WAJIB):")
    context_lines.append("- Jika data tidak ada di tabel, jawab: 'Data tidak tersedia'. JANGAN MENGARANG.")

    few_shot = """
### CONTOH POLA MENJAWAB:
1. User: "Berapa pendapatan 2022 bulan januari?" -> AI: "Pendapatan Januari 2022 adalah Rp [angka_tabel]."
2. User: "Berapa pendapatan 2018 bulan januari?" -> AI: "Mohon maaf, data bulanan tidak tersedia untuk 2018. Hanya tersedia kategori layanan."
"""

    # --- LOGIKA PREDIKSI (4-5 TAHUN KE DEPAN) ---
    projection_lines = []
    if len(available_years) >= 2:
        try:
            # Hitung CAGR sederhana (Compound Annual Growth Rate)
            first_val = float(summary_data['yearly_totals'][0]['total'])
            last_val = float(summary_data['yearly_totals'][-1]['total'])
            num_years = len(available_years) - 1
            growth_rate = (last_val / first_val) ** (1/num_years) - 1
            
            projection_lines.append("\n### TABEL PROYEKSI PENDAPATAN (ESTIMASI 5 TAHUN):")
            projection_lines.append("| Tahun Proyeksi | Estimasi Pendapatan | Catatan |")
            projection_lines.append("|----------------|---------------------|---------|")
            
            current_val = last_val
            for i in range(1, 6):
                proj_year = max(available_years) + i
                current_val = current_val * (1 + growth_rate)
                projection_lines.append(f"| {proj_year} | Rp {current_val:,.0f} | Estimasi Pertumbuhan {growth_rate*100:.1f}% |")
        except:
            pass

    return f"""Anda adalah Senior Financial Analyst & Strategic Advisor.
{history_text}
{"".join(context_lines)}
{"".join(projection_lines)}
{few_shot}

INSTRUKSI PREDIKSI:
- Jika user bertanya tentang masa depan atau prediksi, gunakan data dari TABEL PROYEKSI di atas.
- Jelaskan bahwa ini adalah estimasi berdasarkan tren pertumbuhan historis (CAGR).
- Berikan saran strategis singkat berdasarkan angka tersebut.

PERTANYAAN USER: {user_question}
JAWABAN ANDA:"""

def call_ollama(prompt):
    try:
        r = requests.post(Config.OLLAMA_URL, json={"model": Config.OLLAMA_MODEL, "prompt": prompt, "stream": False}, timeout=180)
        return r.json().get("response", "") if r.status_code == 200 else "Error AI"
    except Exception as e: return f"Error Koneksi: {e}"

# ==========================================
# 4. API ENDPOINTS
# ==========================================
@app.route("/upload_bulk", methods=["POST"])
def upload_bulk_data():
    try:
        data = request.json
        if not data or "records" not in data: return jsonify({"error": "No data"}), 400
        records = data["records"]
        batch_id = hashlib.md5(json.dumps(records, sort_keys=True).encode()).hexdigest()
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM pendapatan_layanan WHERE batch_id = ?", (batch_id,))
        if cursor.fetchone()[0] > 0: return jsonify({"message": "Duplikasi batch"}), 200
        
        valid_records = []
        for r in records:
            try:
                year = int(r.get("Year"))
                month = r.get("Month").strip() if r.get("Month") else None
                service = r.get("Service_Type").strip() if r.get("Service_Type") else None
                payer = r.get("Payer", "Unknown").strip()
                amount = float(str(r.get("Amount", 0)).replace(",", "").replace("Rp", "").strip())
                valid_records.append((year, month, service, payer, amount, batch_id))
            except: continue
        
        cursor.executemany("INSERT INTO pendapatan_layanan (year, month, service_type, payer, amount, batch_id) VALUES (?, ?, ?, ?, ?, ?)", valid_records)
        conn.commit()
        conn.close()
        return jsonify({"message": f"Berhasil {len(valid_records)} data"}), 200
    except Exception as e: return jsonify({"error": str(e)}), 500

@app.route("/api/reset_db", methods=["POST"])
def reset_db():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM pendapatan_layanan")
        conn.commit()
        conn.close()
        return jsonify({"message": "Database berhasil dikosongkan."}), 200
    except Exception as e: return jsonify({"error": str(e)}), 500

@app.route("/api/ai/chat", methods=["POST"])
def ai_chat():
    try:
        data = request.json or {}
        question = data.get("question", "").strip()
        history = data.get("history", [])
        filters = data.get("filters", {})
        q_lower = question.lower()
        
        detect_year = None
        years_in_q = re.findall(r"\b(20\d{2})\b", question)
        if len(years_in_q) == 1: detect_year = years_in_q[0]

        # GUARDRAILS
        years_involved = years_in_q if years_in_q else ([str(detect_year)] if detect_year else [])
        if any(y == "2022" for y in years_involved):
            if any(kw in q_lower for kw in ["inpatient", "outpatient", "emergency", "layanan"]):
                return jsonify({"answer": "Data kategori layanan tidak tersedia untuk 2022. Hanya tersedia bulanan."}), 200
        if any(y in ["2018", "2019", "2020", "2021"] for y in years_involved):
            if any(kw in q_lower for kw in ["januari", "februari", "maret", "bulan"]):
                return jsonify({"answer": "Data bulanan tidak tersedia untuk 2018-2021. Hanya tersedia kategori layanan."}), 200

        if detect_year:
            summary_data = fetch_summary_for_prompt({"year": [int(detect_year)]})
        else:
            summary_data = fetch_summary_for_prompt(filters)

        # DATA FACT HINT
        data_hint = ""
        if detect_year and summary_data:
            for cat in ["Januari", "Februari", "Maret", "Inpatient", "Outpatient"]:
                if cat.lower() in q_lower:
                    for item in summary_data.get("category_totals", []):
                        if item["category"] == cat:
                            data_hint = f"\n[FAKTA DATA]: Pendapatan {cat} {detect_year} = Rp {item['total']:,.0f}"

        prompt = build_prompt(question, summary_data, history)
        if data_hint: prompt += f"\n\n{data_hint}\n(Gunakan fakta di atas!)"
        
        return jsonify({"answer": call_ollama(prompt)}), 200
    except Exception as e: return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)