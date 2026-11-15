import sqlite3
from datetime import datetime, timedelta

def test_queries():
    conn = sqlite3.connect("gym.db")
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = ON;")
    
    print("Testing Q01 (Search clients):")
    cursor.execute("""
        SELECT id, full_name, phone, registration_date
        FROM clients
        WHERE is_active = 1 AND (full_name LIKE ? OR phone LIKE ?)
        ORDER BY registration_date DESC
    """, ("%Иван%", "%Иван%"))
    rows = cursor.fetchall()
    print(f"-> Returned {len(rows)} rows: {rows[:2]}")
    
    print("\nTesting Q02 (Expiring memberships):")
    cur_d = datetime.now().strftime("%Y-%m-%d")
    cursor.execute("""
        SELECT cm.id, c.full_name, cm.end_date, cm.visits_left
        FROM client_memberships cm
        JOIN clients c ON cm.client_id = c.id
        WHERE cm.status = 'active'
          AND cm.end_date BETWEEN ? AND date(?, '+7 days')
    """, (cur_d, cur_d))
    rows = cursor.fetchall()
    print(f"-> Returned {len(rows)} rows: {rows}")
    
    print("\nTesting Q03 (JOIN 5 tables - Visits log):")
    cursor.execute("""
        SELECT v.id, c.full_name, mt.name, l.locker_number, v.entry_time, v.exit_time
        FROM visits v
        JOIN client_memberships cm ON v.client_membership_id = cm.id
        JOIN clients c ON cm.client_id = c.id
        JOIN membership_types mt ON cm.membership_type_id = mt.id
        LEFT JOIN lockers l ON v.locker_id = l.id
        LIMIT 5
    """)
    rows = cursor.fetchall()
    print(f"-> Returned {len(rows)} sample rows: {rows[0]}")
    
    print("\nTesting Q06 (GROUP BY - Revenue by payment type in BYN):")
    cursor.execute("""
        SELECT payment_type, COUNT(*), ROUND(SUM(amount), 2), ROUND(AVG(amount), 2)
        FROM payments
        GROUP BY payment_type
    """)
    for r in cursor.fetchall():
        print(f"-> {r}")
        
    print("\nTesting Q07 (GROUP BY + HAVING - Trainers):")
    cursor.execute("""
        SELECT t.full_name, COUNT(ts.id), ROUND(SUM(ts.price), 2)
        FROM trainers t
        JOIN training_sessions ts ON t.id = ts.trainer_id
        WHERE ts.status = 'completed'
        GROUP BY t.id, t.full_name
        HAVING COUNT(ts.id) >= 2
    """)
    for r in cursor.fetchall():
        print(f"-> {r}")
        
    print("\nTesting Q08 (CTE - High value clients):")
    cursor.execute("""
        WITH client_spending AS (
            SELECT c.id AS client_id, c.full_name, SUM(p.amount) AS total_spent
            FROM clients c
            JOIN payments p ON c.id = p.client_id
            GROUP BY c.id, c.full_name
        ),
        average_spending AS (
            SELECT AVG(total_spent) AS avg_spent_overall FROM client_spending
        )
        SELECT cs.client_id, cs.full_name, cs.total_spent
        FROM client_spending cs, average_spending avg_spending
        WHERE cs.total_spent > avg_spending.avg_spent_overall
    """)
    rows = cursor.fetchall()
    print(f"-> Found {len(rows)} high value clients above average")
    
    print("\nTesting Q09 (NOT EXISTS - Sleeping clients):")
    cursor.execute("""
        SELECT c.id, c.full_name, mt.name, cm.start_date
        FROM client_memberships cm
        JOIN clients c ON cm.client_id = c.id
        JOIN membership_types mt ON cm.membership_type_id = mt.id
        WHERE cm.status = 'active'
          AND NOT EXISTS (
              SELECT 1 FROM visits v
              WHERE v.client_membership_id = cm.id
                AND v.entry_time >= date('now', '-30 days')
          )
    """)
    rows = cursor.fetchall()
    print(f"-> Found {len(rows)} sleeping clients: {rows[:3]}")
    
    print("\nTesting EXPLAIN QUERY PLAN (Index justification):")
    cursor.execute("EXPLAIN QUERY PLAN SELECT * FROM visits WHERE exit_time IS NULL;")
    for row in cursor.fetchall():
        print(f"-> visits exit_time plan: {row}")
        
    cursor.execute("EXPLAIN QUERY PLAN SELECT * FROM client_memberships WHERE status = 'active' AND end_date BETWEEN '2026-11-01' AND '2026-11-20';")
    for row in cursor.fetchall():
        print(f"-> memberships plan: {row}")
        
    conn.close()

if __name__ == "__main__":
    test_queries()
