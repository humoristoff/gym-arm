-- ========================================================
-- 12 ОБЯЗАТЕЛЬНЫХ SQL-ЗАПРОСОВ ПО МЕТОДИЧКЕ КУРСОВОГО ПРОЕКТА
-- Предметная область: АРМ администратора тренажёрного зала (Беларусь / BYN)
-- ========================================================

-- --------------------------------------------------------
-- КАТЕГОРИЯ 1: ВЫБОРКА С УСЛОВИЯМИ И СОРТИРОВКОЙ (2 запроса)
-- --------------------------------------------------------

-- Запрос Q01: Поиск активных клиентов по фрагменту имени или телефону с сортировкой по дате регистрации
-- Назначение: Быстрый поиск в интерфейсе администратора
-- Параметры: :search_term = '%Иван%'
SELECT 
    id,
    full_name,
    phone,
    email,
    birth_date,
    registration_date
FROM clients
WHERE is_active = 1 
  AND (full_name LIKE :search_term OR phone LIKE :search_term)
ORDER BY registration_date DESC, full_name ASC;

-- Запрос Q02: Выборка абонементов, срок действия которых истекает в ближайшие 7 дней
-- Назначение: Формирование оперативных задач администратору для предложения продления
-- Параметры: :current_date = date('now')
SELECT 
    cm.id AS membership_id,
    cm.client_id,
    c.full_name AS client_name,
    c.phone AS client_phone,
    cm.start_date,
    cm.end_date,
    cm.visits_left,
    ROUND(julianday(cm.end_date) - julianday(:current_date)) AS days_remaining
FROM client_memberships cm
JOIN clients c ON cm.client_id = c.id
WHERE cm.status = 'active'
  AND cm.end_date BETWEEN :current_date AND date(:current_date, '+7 days')
ORDER BY cm.end_date ASC;


-- --------------------------------------------------------
-- КАТЕГОРИЯ 2: СОЕДИНЕНИЕ ТАБЛИЦ (3 запроса, включая 3+ таблицы)
-- --------------------------------------------------------

-- Запрос Q03: Детальный журнал визитов за указанный период (соединение 5 таблиц!)
-- Назначение: Просмотр истории проходов с полными данными клиента, тарифа и шкафчика
-- Таблицы: visits -> client_memberships -> clients -> membership_types -> lockers
-- Параметры: :start_date, :end_date
SELECT 
    v.id AS visit_id,
    c.full_name AS client_name,
    c.phone AS client_phone,
    mt.name AS tariff_name,
    l.locker_number,
    l.zone AS locker_zone,
    v.entry_time,
    v.exit_time,
    CASE 
        WHEN v.exit_time IS NULL THEN 'В зале'
        ELSE CAST(ROUND((julianday(v.exit_time) - julianday(v.entry_time)) * 24 * 60) AS INTEGER) || ' мин'
    END AS duration
FROM visits v
JOIN client_memberships cm ON v.client_membership_id = cm.id
JOIN clients c ON cm.client_id = c.id
JOIN membership_types mt ON cm.membership_type_id = mt.id
LEFT JOIN lockers l ON v.locker_id = l.id
WHERE v.entry_time BETWEEN :start_date AND :end_date
ORDER BY v.entry_time DESC;

-- Запрос Q04: Расписание персональных тренировок с данными клиента и тренера (соединение 3 таблиц)
-- Назначение: Мониторинг занятости тренеров и клиентов
-- Параметры: :status = 'planned'
SELECT 
    ts.id AS session_id,
    ts.session_date,
    ts.session_time,
    c.full_name AS client_name,
    c.phone AS client_phone,
    t.full_name AS trainer_name,
    t.specialization,
    ts.price,
    ts.status
FROM training_sessions ts
JOIN clients c ON ts.client_id = c.id
JOIN trainers t ON ts.trainer_id = t.id
WHERE ts.status = :status
ORDER BY ts.session_date ASC, ts.session_time ASC;

-- Запрос Q05: Реестр финансовых поступлений с расшифровкой услуги (соединение 4 таблиц)
-- Назначение: Детализация кассовых чеков
-- Параметры: :date_from
SELECT 
    p.id AS payment_id,
    p.payment_date,
    p.amount,
    p.payment_type,
    p.purpose,
    c.full_name AS client_name,
    COALESCE(mt.name, 'Индивидуальная тренировка') AS service_name
FROM payments p
JOIN clients c ON p.client_id = c.id
LEFT JOIN client_memberships cm ON p.client_membership_id = cm.id
LEFT JOIN membership_types mt ON cm.membership_type_id = mt.id
WHERE p.payment_date >= :date_from
ORDER BY p.payment_date DESC;


-- --------------------------------------------------------
-- КАТЕГОРИЯ 3: АГРЕГИРОВАНИЕ И ГРУППИРОВКА (2 запроса, один с HAVING)
-- --------------------------------------------------------

-- Запрос Q06: Финансовый отчёт по способам оплаты с расчётом средних показателей (BYN)
-- Назначение: Анализ структуры выручки клуба
SELECT 
    payment_type,
    COUNT(*) AS total_transactions,
    ROUND(SUM(amount), 2) AS total_revenue,
    ROUND(AVG(amount), 2) AS average_check,
    ROUND(MIN(amount), 2) AS min_payment,
    ROUND(MAX(amount), 2) AS max_payment
FROM payments
GROUP BY payment_type
ORDER BY total_revenue DESC;

-- Запрос Q07: Эффективность тренеров с фильтром по объёму тренировок (с HAVING)
-- Назначение: Определение тренеров-лидеров, проведших более 2 тренировок
SELECT 
    t.id AS trainer_id,
    t.full_name AS trainer_name,
    t.specialization,
    COUNT(ts.id) AS completed_trainings,
    ROUND(SUM(ts.price), 2) AS total_training_revenue,
    ROUND(AVG(ts.price), 2) AS avg_training_price
FROM trainers t
JOIN training_sessions ts ON t.id = ts.trainer_id
WHERE ts.status = 'completed'
GROUP BY t.id, t.full_name, t.specialization
HAVING COUNT(ts.id) >= 2
ORDER BY total_training_revenue DESC;


-- --------------------------------------------------------
-- КАТЕГОРИЯ 4: ПОДЗАПРОС ИЛИ ОБЩЕЕ ТАБЛИЧНОЕ ВЫРАЖЕНИЕ (CTE) (1 запрос)
-- --------------------------------------------------------

-- Запрос Q08: Выявление премиальных клиентов, чьи траты превышают средний чек клиента по залу (с использованием CTE)
-- Назначение: Программа лояльности и персонализированные предложения
WITH client_spending AS (
    SELECT 
        c.id AS client_id,
        c.full_name,
        c.phone,
        SUM(p.amount) AS total_spent,
        COUNT(p.id) AS payments_count
    FROM clients c
    JOIN payments p ON c.id = p.client_id
    GROUP BY c.id, c.full_name, c.phone
),
average_spending AS (
    SELECT AVG(total_spent) AS avg_spent_overall FROM client_spending
)
SELECT 
    cs.client_id,
    cs.full_name,
    cs.phone,
    cs.total_spent,
    cs.payments_count,
    ROUND(cs.total_spent - avg_spending.avg_spent_overall, 2) AS exceeded_by
FROM client_spending cs, average_spending avg_spending
WHERE cs.total_spent > avg_spending.avg_spent_overall
ORDER BY cs.total_spent DESC;


-- --------------------------------------------------------
-- КАТЕГОРИЯ 5: ПОИСК ОТСУТСТВУЮЩИХ СВЯЗЕЙ (1 запрос с NOT EXISTS)
-- --------------------------------------------------------

-- Запрос Q09: Выявление «спящих» клиентов (есть активный абонемент, но нет визитов за последние 30 дней)
-- Назначение: Проблемный отчёт для администратора для звонка/удержания клиента
SELECT 
    c.id AS client_id,
    c.full_name AS client_name,
    c.phone,
    mt.name AS tariff_name,
    cm.start_date,
    cm.end_date,
    cm.visits_left
FROM client_memberships cm
JOIN clients c ON cm.client_id = c.id
JOIN membership_types mt ON cm.membership_type_id = mt.id
WHERE cm.status = 'active'
  AND NOT EXISTS (
      SELECT 1 
      FROM visits v
      WHERE v.client_membership_id = cm.id
        AND v.entry_time >= date('now', '-30 days')
  )
ORDER BY c.full_name ASC;


-- --------------------------------------------------------
-- КАТЕГОРИЯ 6: ИЗМЕНЕНИЕ ДАННЫХ (3 операции: INSERT, UPDATE, DELETE)
-- --------------------------------------------------------

-- Операция Q10 (INSERT): Добавление нового клиента с параметрами
-- Назначение: Регистрация нового посетителя
INSERT INTO clients (full_name, phone, email, birth_date, registration_date, is_active, notes)
VALUES (:full_name, :phone, :email, :birth_date, date('now'), 1, :notes);

-- Операция Q11 (UPDATE): Заморозка абонемента с продлением срока окончания
-- Назначение: Администратор ставит абонемент на паузу по заявлению клиента
UPDATE client_memberships 
SET status = 'frozen',
    end_date = date(end_date, '+' || :freeze_days || ' days')
WHERE id = :membership_id 
  AND status = 'active';

-- Операция Q12 (DELETE): Удаление отменённой персональной тренировки
-- Назначение: Очистка ошибочно созданной или заблаговременно отменённой записи
DELETE FROM training_sessions 
WHERE id = :session_id 
  AND status = 'cancelled';


-- --------------------------------------------------------
-- ПРОВЕРКА ИНДЕКСА ЧЕРЕЗ EXPLAIN QUERY PLAN (п. 7.2 методички)
-- --------------------------------------------------------

EXPLAIN QUERY PLAN
SELECT * FROM visits WHERE exit_time IS NULL;

EXPLAIN QUERY PLAN
SELECT * FROM client_memberships 
WHERE status = 'active' AND end_date BETWEEN date('now') AND date('now', '+7 days');
