import sqlite3
import os
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta

DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "gym.db"))

ROLE_LABELS = {
    "director": "Руководитель клуба",
    "admin": "Администратор зала",
    "trainer": "Тренер",
}

ROLE_PERMISSIONS = {
    "director": {
        "tabs": ("visits", "clients", "memberships", "trainings", "reports"),
        "reports": ("operational", "summary", "problem"),
        "can_manage_visits": True,
        "can_manage_clients": True,
        "can_sell_membership": True,
        "can_delete_training": True,
        "can_reset_db": True,
    },
    "admin": {
        "tabs": ("visits", "clients", "memberships", "trainings", "reports"),
        "reports": ("operational", "problem"),
        "can_manage_visits": True,
        "can_manage_clients": True,
        "can_sell_membership": True,
        "can_delete_training": True,
        "can_reset_db": False,
    },
    "trainer": {
        "tabs": ("visits", "trainings"),
        "reports": (),
        "can_manage_visits": False,
        "can_manage_clients": False,
        "can_sell_membership": False,
        "can_delete_training": False,
        "can_reset_db": False,
    },
}


def hash_password(password: str, salt_hex: str | None = None) -> str:
    """Хеширует пароль алгоритмом PBKDF2-HMAC-SHA256 с 100 000 итераций и случайной солью."""
    salt = salt_hex or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 100_000).hex()
    return f"pbkdf2_sha256$100000${salt}${dk}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Проверяет соответствие пароля сохранённому PBKDF2-HMAC-SHA256 хешу."""
    try:
        alg, iters_str, salt_hex, expected_hex = stored_hash.split("$", 3)
        if alg != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iters_str)
        ).hex()
        return hmac.compare_digest(dk, expected_hex)
    except Exception:
        return False

class DBManager:
    def __init__(self, db_path=DB_PATH):
        self.db_path = db_path
        self._init_db_if_needed()

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _init_db_if_needed(self):
        if not os.path.exists(self.db_path):
            self.reset_database()

    def reset_database(self):
        """Полный сброс и повторная инициализация базы данных тестовыми данными"""
        base_dir = os.path.dirname(__file__)
        schema_path = os.path.join(base_dir, "schema.sql")
        seed_path = os.path.join(base_dir, "seed_data.sql")

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys = OFF;")
        
        cursor.execute("SELECT name, type FROM sqlite_master WHERE type IN ('table', 'view') AND name NOT LIKE 'sqlite_%'")
        objects = cursor.fetchall()
        for name, obj_type in objects:
            cursor.execute(f"DROP {obj_type} IF EXISTS {name}")

        cursor.execute("PRAGMA foreign_keys = ON;")

        with open(schema_path, "r", encoding="utf-8") as f:
            cursor.executescript(f.read())

        with open(seed_path, "r", encoding="utf-8") as f:
            cursor.executescript(f.read())

        conn.commit()
        conn.close()

    def fetch_all(self, query, params=()):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    def fetch_one(self, query, params=()):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            row = cursor.fetchone()
            return dict(row) if row else None

    def execute_non_query(self, query, params=()):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            conn.commit()
            return cursor.lastrowid


    def register_entry_transaction(self, client_membership_id, locker_id):
        """
        Транзакция входа клиента в зал:
        1. Проверка активности абонемента и срока действия
        2. Проверка остатка визитов
        3. Проверка, не находится ли клиент уже в зале
        4. Проверка и захват свободного шкафчика (ограниченный ресурс)
        5. Списание 1 визита (если не безлимит)
        6. Создание записи в журнале visits
        Все шаги атомарны. При любой ошибке - автоматический откат (ROLLBACK).
        """
        conn = self.get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE TRANSACTION;")
            cursor = conn.cursor()

            cursor.execute("""
                SELECT cm.id, cm.client_id, cm.visits_total, cm.visits_left, cm.end_date, cm.status,
                       c.full_name AS client_name
                FROM client_memberships cm
                JOIN clients c ON cm.client_id = c.id
                WHERE cm.id = ?
            """, (client_membership_id,))
            membership = cursor.fetchone()

            if not membership:
                raise ValueError("Указанный абонемент не найден.")

            if membership["status"] != "active":
                raise ValueError(f"Абонемент не активен (текущий статус: {membership['status']}).")

            current_date = datetime.now().strftime("%Y-%m-%d")
            if membership["end_date"] < current_date:
                raise ValueError(f"Срок действия абонемента истёк ({membership['end_date']}).")

            if membership["visits_total"] > 0 and membership["visits_left"] <= 0:
                raise ValueError("На абонементе исчерпан лимит посещений (остаток: 0).")

            cursor.execute("""
                SELECT v.id FROM visits v
                JOIN client_memberships cm ON v.client_membership_id = cm.id
                WHERE cm.client_id = ? AND v.exit_time IS NULL
            """, (membership["client_id"],))
            active_visit = cursor.fetchone()
            if active_visit:
                raise ValueError("Клиент уже зарегистрирован в зале (предыдущий визит не закрыт).")

            if locker_id:
                cursor.execute("SELECT id, locker_number, status FROM lockers WHERE id = ?", (locker_id,))
                locker = cursor.fetchone()
                if not locker:
                    raise ValueError("Выбранный шкафчик не существует.")
                if locker["status"] != "free":
                    raise ValueError(f"Шкафчик №{locker['locker_number']} уже занят или на обслуживании ({locker['status']}).")

                cursor.execute("UPDATE lockers SET status = 'occupied' WHERE id = ?", (locker_id,))

            if membership["visits_total"] > 0:
                cursor.execute("""
                    UPDATE client_memberships 
                    SET visits_left = visits_left - 1,
                        status = CASE WHEN visits_left - 1 = 0 THEN 'completed' ELSE status END
                    WHERE id = ?
                """, (client_membership_id,))

            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("""
                INSERT INTO visits (client_membership_id, locker_id, entry_time, exit_time)
                VALUES (?, ?, ?, NULL)
            """, (client_membership_id, locker_id, now_str))

            conn.commit()
            return True, f"Клиент {membership['client_name']} успешно зарегистрирован на вход!"
        except Exception as e:
            conn.rollback()
            return False, str(e)
        finally:
            conn.close()

    def register_exit_transaction(self, visit_id):
        """
        Транзакция фиксации выхода клиента из зала:
        1. Проверка существования незакрытого визита
        2. Фиксация времени выхода exit_time
        3. Освобождение закреплённого шкафчика (status = 'free')
        """
        conn = self.get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE TRANSACTION;")
            cursor = conn.cursor()

            cursor.execute("""
                SELECT v.id, v.locker_id, v.exit_time, c.full_name AS client_name, l.locker_number
                FROM visits v
                JOIN client_memberships cm ON v.client_membership_id = cm.id
                JOIN clients c ON cm.client_id = c.id
                LEFT JOIN lockers l ON v.locker_id = l.id
                WHERE v.id = ?
            """, (visit_id,))
            visit = cursor.fetchone()

            if not visit:
                raise ValueError("Запись о визите не найдена.")
            if visit["exit_time"] is not None:
                raise ValueError("Данный визит уже был завершён ранее.")

            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            cursor.execute("UPDATE visits SET exit_time = ? WHERE id = ?", (now_str, visit_id))

            if visit["locker_id"]:
                cursor.execute("UPDATE lockers SET status = 'free' WHERE id = ?", (visit["locker_id"],))

            conn.commit()
            locker_info = f", шкафчик №{visit['locker_number']} освобождён" if visit['locker_id'] else ""
            return True, f"Выход клиента {visit['client_name']} зафиксирован{locker_info}."
        except Exception as e:
            conn.rollback()
            return False, str(e)
        finally:
            conn.close()

    def sell_membership_transaction(self, client_id, membership_type_id, payment_type, start_date=None):
        """
        Транзакция продажи абонемента клиенту:
        1. Чтение параметров тарифа (цена, срок, лимит)
        2. Расчёт даты окончания
        3. Создание записи client_memberships
        4. Создание записи payments в кассе
        """
        conn = self.get_connection()
        try:
            conn.execute("BEGIN IMMEDIATE TRANSACTION;")
            cursor = conn.cursor()

            cursor.execute("SELECT * FROM membership_types WHERE id = ? AND is_active = 1", (membership_type_id,))
            mtype = cursor.fetchone()
            if not mtype:
                raise ValueError("Выбранный тариф не найден или не активен.")

            if not start_date:
                start_date = datetime.now().strftime("%Y-%m-%d")

            start_dt = datetime.strptime(start_date, "%Y-%m-%d")
            end_dt = start_dt + timedelta(days=mtype["duration_days"])
            end_date = end_dt.strftime("%Y-%m-%d")

            cursor.execute("""
                INSERT INTO client_memberships (
                    client_id, membership_type_id, purchase_date, start_date, end_date,
                    visits_total, visits_left, purchase_price, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'active')
            """, (
                client_id, membership_type_id, datetime.now().strftime("%Y-%m-%d"),
                start_date, end_date, mtype["visits_limit"], mtype["visits_limit"],
                mtype["price"]
            ))
            membership_id = cursor.lastrowid

            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("""
                INSERT INTO payments (client_id, client_membership_id, payment_date, amount, payment_type, purpose)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                client_id, membership_id, now_str, mtype["price"], payment_type,
                f"Оплата абонемента '{mtype['name']}' (ID: {membership_id})"
            ))

            conn.commit()
            return True, f"Абонемент '{mtype['name']}' успешно оформлен и оплачен!"
        except Exception as e:
            conn.rollback()
            return False, str(e)
        finally:
            conn.close()

    def delete_client_safe(self, client_id):
        """
        Безопасное удаление / архивация клиента:
        Если у клиента есть история посещений или платежей - СУБД сгенерирует ошибку FOREIGN KEY RESTRICT.
        В таком случае приложение предлагает перевести клиента в архив (is_active = 0).
        """
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM clients WHERE id = ?", (client_id,))
            conn.commit()
            return True, "deleted", "Клиент успешно и полностью удален из базы."
        except sqlite3.IntegrityError:
            return False, "restricted", "Невозможно физически удалить клиента: по нему сохранена история абонементов, визитов или платежей.\nПредлагается архивировать клиента (скрыть из активных списков)."
        except Exception as e:
            return False, "error", str(e)
        finally:
            conn.close()


    def authenticate_user(self, username: str, password: str):
        """Проверяет логин и пароль сотрудника с использованием PBKDF2-HMAC-SHA256."""
        uname = (username or "").strip()
        if not uname or not password:
            return None
        user = self.fetch_one(
            """SELECT id, username, full_name, role, password_hash, trainer_id, is_active
               FROM users WHERE username = ?""",
            (uname,),
        )
        if not user or user["is_active"] != 1:
            return None
        if not verify_password(password, user["password_hash"]):
            return None
        return {
            "id": user["id"],
            "username": user["username"],
            "full_name": user["full_name"],
            "role": user["role"],
            "trainer_id": user["trainer_id"],
        }

    def get_active_users(self):
        """Возвращает список активных сотрудников без хешей паролей."""
        return self.fetch_all(
            """SELECT id, username, full_name, role, trainer_id
               FROM users WHERE is_active = 1 ORDER BY id ASC"""
        )

    @staticmethod
    def get_role_permissions(role: str) -> dict:
        """Возвращает матрицу прав доступа для указанной роли."""
        return ROLE_PERMISSIONS.get(role, ROLE_PERMISSIONS["trainer"])

    @staticmethod
    def has_permission(role: str, key: str) -> bool:
        """Проверяет наличие заданного разрешения у роли пользователя."""
        return bool(ROLE_PERMISSIONS.get(role, {}).get(key, False))
