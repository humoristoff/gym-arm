"""
Главная точка входа в приложение «АРМ администратора тренажёрного зала»
Курсовой проект по проектированию баз данных
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database.db_manager import DBManager
from gui.app import MainApp

def main():
    print("Запуск АРМ спортивного клуба...")
    db_manager = DBManager()
    app = MainApp(db_manager, require_login=True)
    if not app.login_cancelled:
        app.mainloop()

if __name__ == "__main__":
    main()
