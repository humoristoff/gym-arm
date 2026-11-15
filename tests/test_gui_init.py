import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.db_manager import DBManager
from gui.app import MainApp

def test_gui():
    print("Testing GUI initialization...")
    db = DBManager()
    app = MainApp(db)
    
    # Run one update cycle
    app.update()
    
    # Switch between all tabs to verify each frame's loading and SQL
    for tab_id in ["visits", "clients", "memberships", "trainings", "reports"]:
        print(f"Switching to tab: {tab_id}...")
        app.select_tab(tab_id)
        app.update()
        
    # Test switching reports inside reports_frame
    rep_frame = app.frames["reports"]
    for rep in ["operational", "summary", "problem"]:
        print(f"Switching report type to: {rep}...")
        rep_frame._switch_report(rep)
        app.update()

    print("Closing app...")
    app.destroy()
    print("GUI INITIALIZATION AND ALL TABS VERIFIED SUCCESSFULLY!")

if __name__ == "__main__":
    test_gui()
