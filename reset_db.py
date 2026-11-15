"""
Скрипт восстановления демонстрационного состояния базы данных (п. 9.3 методички)
"""
import os
import sys

# Добавляем текущую директорию в путь
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database.db_manager import DBManager

def main():
    print("Инициализация и восстановление базы данных gym.db...")
    db = DBManager()
    db.reset_database()
    print("База данных успешно восстановлена к исходному демонстрационному состоянию!")

if __name__ == "__main__":
    main()
