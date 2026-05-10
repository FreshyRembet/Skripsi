import sqlite3

def inspect_db():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    
    # List tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    print("Tables:", tables)
    
    for table in tables:
        table_name = table[0]
        print(f"\nSchema for {table_name}:")
        cursor.execute(f"PRAGMA table_info({table_name});")
        info = cursor.fetchall()
        for col in info:
            print(col)
            
        # Sample data to see years
        try:
            # Try to find a year column
            cursor.execute(f"SELECT DISTINCT year FROM {table_name} ORDER BY year;")
            years = cursor.fetchall()
            print(f"Years in {table_name}:", [y[0] for y in years])
        except Exception as e:
            print(f"Could not find 'year' column in {table_name}: {e}")

    conn.close()

if __name__ == "__main__":
    inspect_db()
