import sqlite3
import os

db_path = "database.db"

def find_number():
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("Checking February 2022 raw data...")
    cursor.execute("SELECT SUM(amount) FROM pendapatan_layanan WHERE year = 2022 AND month = 'Februari'")
    res = cursor.fetchone()
    print(f"Total Februari 2022: {res[0]}")
    
    print("\nChecking for the AI's number 59819189941...")
    # Search for anything close to that number
    cursor.execute("SELECT * FROM pendapatan_layanan WHERE amount > 50000000000 AND amount < 70000000000")
    rows = cursor.fetchall()
    for row in rows:
        print(row)
        
    conn.close()

if __name__ == "__main__":
    find_number()
