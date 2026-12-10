import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.db_manager import DBManager
from gui.app import MainApp

def test_gui():
    print("Testing GUI initialization...")
    db = DBManager()
    app = MainApp(db)
    
    app.update()
    
    for tab_id in ["visits", "clients", "memberships", "trainings", "reports"]:
        print(f"Switching to tab: {tab_id}...")
        app.select_tab(tab_id)
        app.update()
        
    rep_frame = app.frames["reports"]
    for rep in ["operational", "summary", "problem"]:
        print(f"Switching report type to: {rep}...")
        rep_frame._switch_report(rep)
        app.update()

    for test_user in [
        {"id": 2, "username": "admin", "full_name": "Белова Анна Сергеевна", "role": "admin", "trainer_id": None},
        {"id": 3, "username": "trainer", "full_name": "Ковалёв Сергей Викторович", "role": "trainer", "trainer_id": 1},
    ]:
        print(f"Applying role: {test_user['role']}...")
        app.apply_user_role(test_user)
        app.update()

    print("Closing app...")
    app.destroy()
    print("GUI INITIALIZATION AND ALL TABS VERIFIED SUCCESSFULLY!")

if __name__ == "__main__":
    test_gui()
