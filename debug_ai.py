
import sys
import os
from backend import server
from backend.config import Config

def test_ai_context():
    print(f"DB Path from Config: {Config.SQLITE_DB_PATH}")
    print(f"DB File exists: {os.path.exists(Config.SQLITE_DB_PATH)}")
    
    # Simulate empty filters (All Years)
    filters = {'year': 'Semua Tahun', 'payers': [], 'categories': []}
    
    context = server.fetch_summary_for_prompt(filters)
    if context:
        print(f"Grand Total: {context.get('grand_total')}")
        print(f"Yearly Totals: {context.get('yearly_totals')}")
        if context.get('grand_total') == 0:
            print("WARNING: Data is 0. Checking table content directly...")
            conn = server.get_db_connection()
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM pendapatan_layanan")
            count = cur.fetchone()[0]
            print(f"Direct Count: {count}")
            
            cur.execute("SELECT * FROM pendapatan_layanan LIMIT 2")
            print(f"Sample data: {cur.fetchall()}")
            conn.close()
    else:
        print("Context is None!")

if __name__ == "__main__":
    test_ai_context()