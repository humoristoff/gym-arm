import sqlite3
import os

def test_db():
    db_file = "gym.db"
    if os.path.exists(db_file):
        os.remove(db_file)
        
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = ON;")
    
    with open("database/schema.sql", "r", encoding="utf-8") as f:
        schema_sql = f.read()
    cursor.executescript(schema_sql)
    
    with open("database/seed_data.sql", "r", encoding="utf-8") as f:
        seed_sql = f.read()
    cursor.executescript(seed_sql)
    
    conn.commit()
    
    # Check tables and row counts
    tables = [
        "clients", "membership_types", "client_memberships", 
        "trainers", "lockers", "visits", "training_sessions", "payments"
    ]
    print("--- Table row counts ---")
    for tbl in tables:
        cursor.execute(f"SELECT COUNT(*) FROM {tbl}")
        count = cursor.fetchone()[0]
        print(f"{tbl}: {count} rows")
        
    print("\n--- Views verification ---")
    cursor.execute("SELECT COUNT(*) FROM v_current_gym_load")
    print(f"v_current_gym_load: {cursor.fetchone()[0]} active people in gym")
    
    cursor.execute("SELECT COUNT(*) FROM v_client_active_memberships")
    print(f"v_client_active_memberships: {cursor.fetchone()[0]} active memberships")
    
    # Check FK enforcement
    print("\n--- FK Enforcement Test ---")
    try:
        cursor.execute("INSERT INTO visits (client_membership_id, entry_time) VALUES (99999, '2024-10-25 12:00:00')")
        print("ERROR: FK constraint failed to stop invalid reference!")
    except sqlite3.IntegrityError as e:
        print(f"SUCCESS: FK violation properly blocked by DB: {e}")
        
    conn.close()

if __name__ == "__main__":
    test_db()
