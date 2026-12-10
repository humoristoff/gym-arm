"""
Комплексный набор из 17 тестовых случаев (Раздел 10 и п. 6.4 методички)
Настройки: номера Республики Беларусь (+375) и валюта BYN.
"""
import sys
import os
import sqlite3
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.db_manager import DBManager

def run_all_tests():
    print("=" * 70)
    print("ЗАПУСК ПРОВЕРКИ 17 ТЕСТОВЫХ СЛУЧАЕВ (Раздел 10 и п. 6.4 методички)")
    print("=" * 70)

    db = DBManager()
    db.reset_database()

    results = []

    def log_test(t_id, req, name, expected, actual, passed):
        status_str = "ПРОЙДЕН (PASSED)" if passed else "ПРОВАЛЕН (FAILED)"
        print(f"[{status_str}] {t_id}: {name}")
        results.append({
            "id": t_id,
            "req": req,
            "name": name,
            "expected": expected,
            "actual": actual,
            "status": "Пройден" if passed else "Провален"
        })

    try:
        c_id = db.execute_non_query(
            "INSERT INTO clients (full_name, phone, registration_date, is_active) VALUES (?, ?, date('now'), 1)",
            ("Тестовый Сквозной Клиент", "+375290001122")
        )
        sell_ok, sell_msg = db.sell_membership_transaction(c_id, 3, "card")
        cm = db.fetch_one("SELECT id, visits_left FROM client_memberships WHERE client_id = ? AND status = 'active'", (c_id,))
        entry_ok, entry_msg = db.register_entry_transaction(cm["id"], 5)
        v = db.fetch_one("SELECT id FROM visits WHERE client_membership_id = ? AND exit_time IS NULL", (cm["id"],))
        exit_ok, exit_msg = db.register_exit_transaction(v["id"])
        
        l_status = db.fetch_one("SELECT status FROM lockers WHERE id = 5")["status"]
        cm_updated = db.fetch_one("SELECT visits_left FROM client_memberships WHERE id = ?", (cm["id"],))

        passed = (sell_ok and entry_ok and exit_ok and l_status == 'free' and cm_updated["visits_left"] == cm["visits_left"] - 1)
        log_test("TC-01", "ФТ-01..04", "Сквозной бизнес-процесс: клиент -> продажа -> вход -> выход",
                 "Успешное завершение цикла, шкафчик освобождён, визит списан",
                 f"Шкафчик: {l_status}, визитов осталось: {cm_updated['visits_left']}", passed)
    except Exception as e:
        log_test("TC-01", "ФТ-01..04", "Сквозной бизнес-процесс", "Успех", str(e), False)

    try:
        c_new_id = db.execute_non_query(
            "INSERT INTO clients (full_name, phone, notes) VALUES (?, ?, ?)",
            ("Семёнов Пётр Ильич", "+375298887766", "Первичная заметка")
        )
        db.execute_non_query("UPDATE clients SET notes = ? WHERE id = ?", ("Обновлённая заметка", c_new_id))
        
        db_restarted = DBManager()
        c_check = db_restarted.fetch_one("SELECT full_name, notes FROM clients WHERE id = ?", (c_new_id,))
        passed = (c_check and c_check["notes"] == "Обновлённая заметка")
        log_test("TC-02", "ФТ-01", "Добавление/изменение клиента и проверка персистентности",
                 "Данные сохранены в файле БД после переподключения",
                 f"ФИО: {c_check['full_name']}, Заметка: {c_check['notes']}", passed)
    except Exception as e:
        log_test("TC-02", "ФТ-01", "Персистентность данных", "Успех", str(e), False)

    conn = db.get_connection()
    try:
        conn.execute("INSERT INTO clients (full_name, phone) VALUES (NULL, '+375291110000')")
        conn.commit()
        log_test("TC-03", "ПР-01", "Пропуск обязательного поля full_name (NOT NULL)", "Отказ СУБД", "Запись создана", False)
    except sqlite3.IntegrityError as e:
        conn.rollback()
        log_test("TC-03", "ПР-01", "Пропуск обязательного поля full_name (NOT NULL)", "Отказ СУБД NOT NULL", str(e), True)
    finally:
        conn.close()

    conn = db.get_connection()
    try:
        conn.execute("INSERT INTO membership_types (name, duration_days, visits_limit, price) VALUES ('Невалидный', 30, 10, -50.0)")
        conn.commit()
        log_test("TC-04", "ПР-01", "Ввод отрицательной цены тарифа (CHECK constraint)", "Отказ СУБД", "Запись создана", False)
    except sqlite3.IntegrityError as e:
        conn.rollback()
        log_test("TC-04", "ПР-01", "Ввод отрицательной цены тарифа (CHECK constraint)", "Отказ СУБД (CHECK failed)", str(e), True)
    finally:
        conn.close()

    conn = db.get_connection()
    try:
        conn.execute("INSERT INTO clients (full_name, phone) VALUES ('Дублер', '+375291112233')")
        conn.commit()
        log_test("TC-05", "ФТ-01", "Попытка создания дубликата уникального телефона (UNIQUE)", "Отказ СУБД UNIQUE", "Дубликат создан", False)
    except sqlite3.IntegrityError as e:
        conn.rollback()
        log_test("TC-05", "ФТ-01", "Попытка создания дубликата уникального телефона (UNIQUE)", "Отказ СУБД (UNIQUE failed)", str(e), True)
    finally:
        conn.close()

    conn = db.get_connection()
    try:
        conn.execute("INSERT INTO client_memberships (client_id, membership_type_id, start_date, end_date, visits_total, visits_left, purchase_price) VALUES (99999, 1, '2026-01-01', '2026-02-01', 10, 10, 110.0)")
        conn.commit()
        log_test("TC-06", "ПР-04", "Запись с несуществующим клиентом (FOREIGN KEY constraint)", "Отказ СУБД FK", "Запись создана", False)
    except sqlite3.IntegrityError as e:
        conn.rollback()
        log_test("TC-06", "ПР-04", "Запись с несуществующим клиентом (FOREIGN KEY constraint)", "Отказ СУБД (FOREIGN KEY failed)", str(e), True)
    finally:
        conn.close()

    try:
        ts_id = db.execute_non_query(
            "INSERT INTO training_sessions (client_id, trainer_id, session_date, session_time, price, status) VALUES (1, 1, '2026-12-01', '12:00', 45.0, 'cancelled')"
        )
        db.execute_non_query("DELETE FROM training_sessions WHERE id = ? AND status = 'cancelled'", (ts_id,))
        check = db.fetch_one("SELECT id FROM training_sessions WHERE id = ?", (ts_id,))
        passed = (check is None)
        log_test("TC-07", "ФТ-05 / Q12", "Удаление разрешённой записи (отменённая тренировка)", "Запись удалена из базы", "Запись отсутствует", passed)
    except Exception as e:
        log_test("TC-07", "ФТ-05 / Q12", "Удаление разрешённой записи", "Успех", str(e), False)

    try:
        success, action, msg = db.delete_client_safe(client_id=1)
        passed = (success is False and action == "restricted")
        log_test("TC-08", "ПР-04", "Попытка удаления клиента с историей операций (ON DELETE RESTRICT)",
                 "Блокировка удаления, предложение архивации", f"Action: {action}, Msg: {msg[:40]}...", passed)
    except Exception as e:
        log_test("TC-08", "ПР-04", "Запрет удаления клиента с историей", "Отказ", str(e), False)

    try:
        res = db.fetch_all("SELECT id, full_name FROM clients WHERE is_active = 1 AND (full_name LIKE '%Иван%' OR phone LIKE '%Иван%')")
        passed = len(res) >= 1 and all("Иван" in r["full_name"] for r in res)
        log_test("TC-09", "ФТ-07", "Поиск по двум признакам и совместный фильтр статуса",
                 "Выборка записей, строго удовлетворяющих всем критериям", f"Найдено: {len(res)} записей", passed)
    except Exception as e:
        log_test("TC-09", "ФТ-07", "Поиск и фильтрация", "Успех", str(e), False)

    try:
        res = db.fetch_all("SELECT id FROM clients WHERE full_name LIKE '%НЕСУЩЕСТВУЮЩИЙ_КЛИЕНТ_XYZ%'")
        passed = len(res) == 0
        log_test("TC-10", "ФТ-07", "Поиск с заведомо отсутствующим значением", "Пустой список (0 записей)", f"Найдено: {len(res)}", passed)
    except Exception as e:
        log_test("TC-10", "ФТ-07", "Поиск без результатов", "0 записей", str(e), False)

    try:
        active_in_gym = db.fetch_all("SELECT * FROM v_current_gym_load")
        passed = len(active_in_gym) > 0 and all(r["locker_number"] is not None for r in active_in_gym)
        log_test("TC-11", "ФТ-08", "Формирование оперативного отчёта (v_current_gym_load)",
                 "Список текущих посетителей с номерами шкафчиков и временем входа", f"Найдено {len(active_in_gym)} человек в зале", passed)
    except Exception as e:
        log_test("TC-11", "ФТ-08", "Оперативный отчёт", "Успех", str(e), False)

    try:
        now_str = datetime.now().strftime("%Y-%m-%d")
        past_str = (datetime.now() - timedelta(days=60)).strftime("%Y-%m-%d")
        res = db.fetch_all("""
            SELECT mt.name, COUNT(cm.id) AS cnt, SUM(cm.purchase_price) AS sm
            FROM client_memberships cm
            JOIN membership_types mt ON cm.membership_type_id = mt.id
            WHERE cm.purchase_date BETWEEN ? AND ?
            GROUP BY mt.name
        """, (past_str, now_str))
        passed = len(res) > 0 and all(r["sm"] > 0 for r in res)
        log_test("TC-12", "ФТ-08", "Формирование сводного отчёта по выручке за период",
                 "Корректный расчёт сумм и количества проданных абонементов", f"Групп: {len(res)}, итог посчитан", passed)
    except Exception as e:
        log_test("TC-12", "ФТ-08", "Сводный отчёт", "Успех", str(e), False)

    try:
        sleeping = db.fetch_all("""
            SELECT c.id, c.full_name
            FROM client_memberships cm
            JOIN clients c ON cm.client_id = c.id
            WHERE cm.status = 'active'
              AND NOT EXISTS (
                  SELECT 1 FROM visits v
                  WHERE v.client_membership_id = cm.id
                    AND v.entry_time >= date('now', '-30 days')
              )
        """)
        passed = len(sleeping) > 0
        log_test("TC-13", "ФТ-08 / Q09", "Проблемный отчёт: поиск спящих клиентов через NOT EXISTS",
                 "Выявление клиентов с оплаченным тарифом без единого визита", f"Найдено спящих клиентов: {len(sleeping)}", passed)
    except Exception as e:
        log_test("TC-13", "ФТ-08 / Q09", "Проблемный отчёт", "Успех", str(e), False)

    try:
        comp_m = db.fetch_one("SELECT id FROM client_memberships WHERE visits_total > 0 AND visits_left = 0")
        free_locker = db.fetch_one("SELECT id FROM lockers WHERE status = 'free'")
        
        visits_before = db.fetch_one("SELECT COUNT(*) AS cnt FROM visits")["cnt"]
        lockers_before = db.fetch_one("SELECT status FROM lockers WHERE id = ?", (free_locker["id"],))["status"]

        ok, msg = db.register_entry_transaction(comp_m["id"], free_locker["id"])

        visits_after = db.fetch_one("SELECT COUNT(*) AS cnt FROM visits")["cnt"]
        lockers_after = db.fetch_one("SELECT status FROM lockers WHERE id = ?", (free_locker["id"],))["status"]

        passed = (ok is False and visits_before == visits_after and lockers_before == lockers_after)
        log_test("TC-14", "ПР-02 / 6.3", "Атомарный откат транзакции при исчерпанном лимите посещений",
                 "Отказ операции, неизменность журнала visits и статуса шкафчика (ROLLBACK)",
                 f"Отказ: {msg}, Шкафчик остался: {lockers_after}", passed)
    except Exception as e:
        log_test("TC-14", "ПР-02 / 6.3", "Откат транзакции", "ROLLBACK", str(e), False)

    try:
        db.reset_database()
        cnt_visits = db.fetch_one("SELECT COUNT(*) AS cnt FROM visits")["cnt"]
        cnt_clients = db.fetch_one("SELECT COUNT(*) AS cnt FROM clients")["cnt"]
        passed = (cnt_visits >= 50 and cnt_clients >= 20)
        log_test("TC-15", "9.3", "Восстановление демонстрационной базы из скриптов",
                 "База пересоздана, загружено > 50 визитов и > 20 клиентов",
                 f"Визитов: {cnt_visits}, Клиентов: {cnt_clients}", passed)
    except Exception as e:
        log_test("TC-15", "9.3", "Восстановление БД", "Успех", str(e), False)

    try:
        from database.db_manager import hash_password
        seeded = db.get_active_users()
        hashes_ok = all(
            r["password_hash"].startswith("pbkdf2_sha256$100000$")
            for r in db.fetch_all("SELECT password_hash FROM users")
        )
        tmp_hash = hash_password("TestPass_Temp99")
        db.execute_non_query(
            "INSERT INTO users (username, full_name, role, password_hash, is_active) VALUES (?, ?, ?, ?, 1)",
            ("test_temp_user", "Тестовый Сотрудник", "admin", tmp_hash),
        )
        ok_user = db.authenticate_user("test_temp_user", "TestPass_Temp99")
        bad_user = db.authenticate_user("test_temp_user", "WrongPass")
        db.execute_non_query("DELETE FROM users WHERE username = ?", ("test_temp_user",))
        passed = (len(seeded) >= 3 and hashes_ok and ok_user is not None and ok_user["role"] == "admin" and bad_user is None)
        log_test("TC-16", "6.4 / 10.1", "Проверка аутентификации и PBKDF2-хеширования паролей",
                 "3 роли в таблице users с PBKDF2-хешами; верный пароль принят, неверный отклонён",
                 f"Учётных записей: {len(seeded)}, верный вход: {ok_user is not None}, отказ: {bad_user is None}", passed)
    except Exception as e:
        log_test("TC-16", "6.4 / 10.1", "Аутентификация", "Успех", str(e), False)

    try:
        p_dir = db.get_role_permissions("director")
        p_adm = db.get_role_permissions("admin")
        p_trn = db.get_role_permissions("trainer")
        passed = (
            "summary" in p_dir["reports"] and p_dir["can_reset_db"] is True
            and "summary" not in p_adm["reports"] and p_adm["can_sell_membership"] is True and p_adm["can_reset_db"] is False
            and p_trn["can_manage_clients"] is False and p_trn["can_sell_membership"] is False
            and p_trn["can_delete_training"] is False and len(p_trn["reports"]) == 0
        )
        log_test("TC-17", "10.1", "Проверка матрицы разграничения прав доступа для 3 ролей",
                 "Руководитель — полный доступ; Администратор — без сводки и сброса БД; Тренер — без кассы и отчётов",
                 "Матрица прав director/admin/trainer подтверждена", passed)
    except Exception as e:
        log_test("TC-17", "10.1", "Права доступа", "Успех", str(e), False)

    print("=" * 70)
    passed_count = sum(1 for r in results if r["status"] == "Пройден")
    print(f"ИТОГ: Пройдено {passed_count} из {len(results)} тестов!")
    print("=" * 70)
    return results

if __name__ == "__main__":
    run_all_tests()
