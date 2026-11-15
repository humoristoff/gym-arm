from database.db_manager import DBManager

def test_transactions():
    db = DBManager()
    
    print("1. Testing Entry Transaction for client 1 (membership 2, locker 2)...")
    success, msg = db.register_entry_transaction(client_membership_id=2, locker_id=2)
    print(f"Result: {success}, Message: {msg}")
    
    print("\n2. Testing Duplicate Entry (should fail: client already in gym)...")
    success, msg = db.register_entry_transaction(client_membership_id=2, locker_id=4)
    print(f"Result: {success}, Message: {msg}")
    assert success is False
    
    print("\n3. Testing Entry with Occupied Locker (should fail: locker already occupied)...")
    # locker 2 is now occupied
    success, msg = db.register_entry_transaction(client_membership_id=3, locker_id=2)
    print(f"Result: {success}, Message: {msg}")
    assert success is False
    
    print("\n4. Testing Exit Transaction...")
    # Find active visit for client 1
    active_visit = db.fetch_one("SELECT v.id FROM visits v JOIN client_memberships cm ON v.client_membership_id = cm.id WHERE cm.client_id = 1 AND v.exit_time IS NULL")
    if active_visit:
        success, msg = db.register_exit_transaction(active_visit["id"])
        print(f"Exit Result: {success}, Message: {msg}")
        assert success is True
        
    print("\n5. Testing Safe Client Delete (Client 1 has history -> should return restricted)...")
    success, action, msg = db.delete_client_safe(client_id=1)
    print(f"Delete Result: {success}, Action: {action}, Message:\n{msg}")
    assert action == "restricted"
    
    print("\nALL TRANSACTION TESTS PASSED!")

if __name__ == "__main__":
    test_transactions()
