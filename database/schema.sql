-- Включение поддержки внешних ключей
PRAGMA foreign_keys = ON;

-- 1. Таблица клиентов
CREATE TABLE IF NOT EXISTS clients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL CHECK(length(trim(full_name)) >= 2),
    phone TEXT NOT NULL UNIQUE CHECK(length(trim(phone)) >= 7),
    email TEXT CHECK(email IS NULL OR email LIKE '%@%.%'),
    birth_date TEXT CHECK(birth_date IS NULL OR birth_date GLOB '[1-2][0-9][0-9][0-9]-[0-1][0-9]-[0-3][0-9]'),
    registration_date TEXT NOT NULL DEFAULT (date('now')),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),
    notes TEXT
);

-- 2. Таблица справочника видов абонементов
CREATE TABLE IF NOT EXISTS membership_types (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE CHECK(length(trim(name)) >= 2),
    duration_days INTEGER NOT NULL CHECK(duration_days > 0),
    visits_limit INTEGER NOT NULL CHECK(visits_limit >= 0), -- 0 = безлимитный абонемент
    price REAL NOT NULL CHECK(price >= 0),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1))
);

-- 3. Таблица приобретённых клиентами абонементов
CREATE TABLE IF NOT EXISTS client_memberships (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id INTEGER NOT NULL,
    membership_type_id INTEGER NOT NULL,
    purchase_date TEXT NOT NULL DEFAULT (date('now')),
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL CHECK(end_date >= start_date),
    visits_total INTEGER NOT NULL CHECK(visits_total >= 0),
    visits_left INTEGER NOT NULL CHECK(visits_left >= 0),
    purchase_price REAL NOT NULL CHECK(purchase_price >= 0), -- Фиксация цены покупки для истории
    status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active', 'frozen', 'expired', 'completed')),
    FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE RESTRICT,
    FOREIGN KEY (membership_type_id) REFERENCES membership_types(id) ON DELETE RESTRICT
);

-- 4. Таблица тренеров
CREATE TABLE IF NOT EXISTS trainers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL CHECK(length(trim(full_name)) >= 2),
    phone TEXT NOT NULL UNIQUE CHECK(length(trim(phone)) >= 7),
    specialization TEXT NOT NULL,
    hire_date TEXT NOT NULL DEFAULT (date('now')),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1))
);

-- 5. Таблица шкафчиков в раздевалках
CREATE TABLE IF NOT EXISTS lockers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    locker_number INTEGER NOT NULL UNIQUE CHECK(locker_number > 0),
    zone TEXT NOT NULL CHECK(zone IN ('male', 'female')),
    status TEXT NOT NULL DEFAULT 'free' CHECK(status IN ('free', 'occupied', 'maintenance'))
);

-- 6. Таблица журнала посещений зала
CREATE TABLE IF NOT EXISTS visits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_membership_id INTEGER NOT NULL,
    locker_id INTEGER,
    entry_time TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    exit_time TEXT CHECK(exit_time IS NULL OR exit_time >= entry_time),
    FOREIGN KEY (client_membership_id) REFERENCES client_memberships(id) ON DELETE RESTRICT,
    FOREIGN KEY (locker_id) REFERENCES lockers(id) ON DELETE SET NULL
);

-- 7. Таблица персональных тренировок
CREATE TABLE IF NOT EXISTS training_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id INTEGER NOT NULL,
    trainer_id INTEGER NOT NULL,
    session_date TEXT NOT NULL,
    session_time TEXT NOT NULL,
    price REAL NOT NULL CHECK(price >= 0),
    status TEXT NOT NULL DEFAULT 'planned' CHECK(status IN ('planned', 'completed', 'cancelled')),
    notes TEXT,
    FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE RESTRICT,
    FOREIGN KEY (trainer_id) REFERENCES trainers(id) ON DELETE RESTRICT
);

-- 8. Таблица финансовых операций / кассовых чеков
CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id INTEGER NOT NULL,
    client_membership_id INTEGER,
    payment_date TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    amount REAL NOT NULL CHECK(amount > 0),
    payment_type TEXT NOT NULL CHECK(payment_type IN ('cash', 'card', 'online')),
    purpose TEXT NOT NULL,
    FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE RESTRICT,
    FOREIGN KEY (client_membership_id) REFERENCES client_memberships(id) ON DELETE SET NULL
);

-- ========================================================
-- ПРЕДСТАВЛЕНИЯ (VIEW)
-- ========================================================

-- Представление: текущие посетители в зале (незакрытые визиты)
CREATE VIEW IF NOT EXISTS v_current_gym_load AS
SELECT 
    v.id AS visit_id,
    c.id AS client_id,
    c.full_name AS client_name,
    c.phone AS client_phone,
    mt.name AS membership_name,
    cm.visits_left,
    l.locker_number,
    l.zone AS locker_zone,
    v.entry_time,
    CAST((strftime('%s', 'now', 'localtime') - strftime('%s', v.entry_time)) / 60 AS INTEGER) AS minutes_in_gym
FROM visits v
JOIN client_memberships cm ON v.client_membership_id = cm.id
JOIN clients c ON cm.client_id = c.id
JOIN membership_types mt ON cm.membership_type_id = mt.id
LEFT JOIN lockers l ON v.locker_id = l.id
WHERE v.exit_time IS NULL;

-- Представление: сводная информация по активным абонементам клиентов
CREATE VIEW IF NOT EXISTS v_client_active_memberships AS
SELECT 
    cm.id AS membership_id,
    c.id AS client_id,
    c.full_name AS client_name,
    c.phone AS client_phone,
    mt.name AS type_name,
    cm.start_date,
    cm.end_date,
    cm.visits_total,
    cm.visits_left,
    cm.purchase_price,
    cm.status
FROM client_memberships cm
JOIN clients c ON cm.client_id = c.id
JOIN membership_types mt ON cm.membership_type_id = mt.id
WHERE cm.status = 'active';

-- ========================================================
-- ИНДЕКСЫ ДЛЯ ОПТИМИЗАЦИИ
-- ========================================================

-- Индекс для быстрого поиска незакрытых визитов (для оперативного экрана и проверки перед входом)
CREATE INDEX IF NOT EXISTS idx_visits_exit_time ON visits(exit_time);

-- Индекс для отчётов и фильтрации абонементов по статусу и дате окончания
CREATE INDEX IF NOT EXISTS idx_memberships_status_end ON client_memberships(status, end_date);

-- Индекс для быстрого поиска клиентов по номеру телефона и имени
CREATE INDEX IF NOT EXISTS idx_clients_phone_name ON clients(phone, full_name);

-- Индекс для фильтрации платежей по датам (для сводного отчёта о выручке)
CREATE INDEX IF NOT EXISTS idx_payments_date ON payments(payment_date);
