import sqlite3
import random
from datetime import datetime, timedelta

def generate_seed():
    now = datetime.now()

    # Клиенты с белорусскими номерами (+375 29/33/44/25 ...)
    clients = [
        ("Иванов Алексей Сергеевич", "+375291112233", "ivanov@mail.ru", "1992-05-14", (now - timedelta(days=120)).strftime("%Y-%m-%d"), 1, "Постоянный клиент"),
        ("Смирнова Ольга Владимировна", "+375332223344", "smirnova@gmail.com", "1995-08-22", (now - timedelta(days=110)).strftime("%Y-%m-%d"), 1, "Предпочитает вечерние тренировки"),
        ("Кузнецов Дмитрий Павлович", "+375443334455", "kuznetsov@yandex.by", "1988-11-03", (now - timedelta(days=95)).strftime("%Y-%m-%d"), 1, None),
        ("Попова Екатерина Игоревна", "+375254445566", "popova@mail.ru", "1999-03-17", (now - timedelta(days=80)).strftime("%Y-%m-%d"), 1, "Студентка"),
        ("Васильев Михаил Романович", "+375295556677", "vasiliev@gmail.com", "1985-07-30", (now - timedelta(days=70)).strftime("%Y-%m-%d"), 1, "Занимается пауэрлифтингом"),
        ("Соколова Анна Николаевна", "+375336667788", "sokolova@tut.by", "1993-12-05", (now - timedelta(days=65)).strftime("%Y-%m-%d"), 1, None),
        ("Михайлов Артём Викторович", "+375447778899", "artem.m@yandex.by", "1990-09-19", (now - timedelta(days=60)).strftime("%Y-%m-%d"), 1, "Подготовка к соревнованиям"),
        ("Фёдорова Мария Андреевна", "+375258889900", "fed_maria@mail.ru", "1997-04-25", (now - timedelta(days=50)).strftime("%Y-%m-%d"), 1, None),
        ("Морозов Кирилл Денисович", "+375299990011", "morozov.k@gmail.com", "1987-01-15", (now - timedelta(days=45)).strftime("%Y-%m-%d"), 1, None),
        ("Волкова Елена Сергеевна", "+375330001122", "volkova.e@yandex.by", "1994-06-11", (now - timedelta(days=40)).strftime("%Y-%m-%d"), 1, "Занимается с тренером"),
        ("Алексеев Максим Юрьевич", "+375441234567", "alex.max@mail.ru", "1991-10-28", (now - timedelta(days=35)).strftime("%Y-%m-%d"), 1, None),
        ("Лебедева Дарья Олеговна", "+375252345678", "lebedeva.d@gmail.com", "1996-02-14", (now - timedelta(days=30)).strftime("%Y-%m-%d"), 1, None),
        ("Семёнов Илья Борисович", "+375293456789", "semenov.ilya@yandex.by", "1989-08-08", (now - timedelta(days=25)).strftime("%Y-%m-%d"), 1, "Утренний посетитель"),
        ("Егорова Ксения Максимовна", "+375334567890", "egorova.k@mail.ru", "2001-11-20", (now - timedelta(days=20)).strftime("%Y-%m-%d"), 1, "Студентка"),
        ("Павлов Никита Александрович", "+375445678901", "pavlov.n@gmail.com", "1993-04-03", (now - timedelta(days=15)).strftime("%Y-%m-%d"), 1, None),
        ("Козлова Алина Дмитриевна", "+375256789012", "kozlova.alina@tut.by", "1998-07-09", (now - timedelta(days=12)).strftime("%Y-%m-%d"), 1, None),
        ("Степанов Роман Андреевич", "+375297890123", "stepanov.r@yandex.by", "1984-12-30", (now - timedelta(days=10)).strftime("%Y-%m-%d"), 1, "Ветеран спорта"),
        ("Николаева Татьяна Сергеевна", "+375338901234", "nikolaeva.t@mail.ru", "1992-03-25", (now - timedelta(days=8)).strftime("%Y-%m-%d"), 1, None),
        ("Орлов Владислав Константинович", "+375449012345", "orlov.v@gmail.com", "1995-10-12", (now - timedelta(days=5)).strftime("%Y-%m-%d"), 1, None),
        ("Андреева Виктория Игоревна", "+375250123456", "andreeva.v@yandex.by", "2000-05-05", (now - timedelta(days=3)).strftime("%Y-%m-%d"), 1, None),
        ("Макаров Денис Станиславович", "+375291357924", "makarov.d@mail.ru", "1986-09-14", (now - timedelta(days=150)).strftime("%Y-%m-%d"), 0, "Архив: переехал в другой город"),
        ("Захарова Полина Евгеньевна", "+375332468013", "zaharova.p@gmail.com", "1997-01-29", (now - timedelta(days=60)).strftime("%Y-%m-%d"), 1, "Спящий клиент (нет визитов месяц)")
    ]

    # Справочник тарифов в белорусских рублях (BYN)
    membership_types = [
        ("Разовое посещение", 1, 1, 15.0, 1),
        ("Студенческий 8 занятий", 30, 8, 75.0, 1),
        ("Стандарт 12 занятий", 30, 12, 110.0, 1),
        ("Дневной безлимит 1 мес", 30, 0, 125.0, 1),
        ("Полный безлимит 1 мес", 30, 0, 150.0, 1),
        ("Полный безлимит 3 мес", 90, 0, 390.0, 1),
        ("Годовой VIP безлимит", 365, 0, 1350.0, 1),
        ("Архивный тариф 2023", 30, 10, 65.0, 0)
    ]

    # Тренеры с белорусскими номерами
    trainers = [
        ("Ковалёв Сергей Викторович", "+375299991122", "Тяжёлая атлетика, силовой тренинг", (now - timedelta(days=400)).strftime("%Y-%m-%d"), 1),
        ("Белова Марина Юрьевна", "+375338882233", "Стретчинг, пилатес, ЛФК", (now - timedelta(days=300)).strftime("%Y-%m-%d"), 1),
        ("Григорьев Антон Сергеевич", "+375447773344", "Кроссфит, функциональный тренинг", (now - timedelta(days=250)).strftime("%Y-%m-%d"), 1),
        ("Мельникова Кристина Игоревна", "+375256664455", "Фитнес-бикини, снижение веса", (now - timedelta(days=180)).strftime("%Y-%m-%d"), 1),
        ("Тарасов Евгений Владимирович", "+375295555566", "Бодибилдинг, реабилитация", (now - timedelta(days=100)).strftime("%Y-%m-%d"), 1)
    ]

    # Lockers: 15 male (101-115) and 15 female (201-215)
    lockers = []
    for num in range(101, 116):
        status = 'maintenance' if num == 115 else 'free'
        lockers.append((num, 'male', status))
    for num in range(201, 216):
        status = 'maintenance' if num == 215 else 'free'
        lockers.append((num, 'female', status))

    sql_statements = ["-- Тестовое наполнение базы данных тренажёрного зала (Беларусь / BYN)\nPRAGMA foreign_keys = ON;\n"]

    for c in clients:
        notes_val = f"'{c[6]}'" if c[6] else "NULL"
        sql_statements.append(f"INSERT INTO clients (full_name, phone, email, birth_date, registration_date, is_active, notes) VALUES ('{c[0]}', '{c[1]}', '{c[2]}', '{c[3]}', '{c[4]}', {c[5]}, {notes_val});")

    for m in membership_types:
        sql_statements.append(f"INSERT INTO membership_types (name, duration_days, visits_limit, price, is_active) VALUES ('{m[0]}', {m[1]}, {m[2]}, {m[3]}, {m[4]});")

    for t in trainers:
        sql_statements.append(f"INSERT INTO trainers (full_name, phone, specialization, hire_date, is_active) VALUES ('{t[0]}', '{t[1]}', '{t[2]}', '{t[3]}', {t[4]});")

    for l in lockers:
        sql_statements.append(f"INSERT INTO lockers (locker_number, zone, status) VALUES ({l[0]}, '{l[1]}', '{l[2]}');")

    def rel_date(days):
        return (now + timedelta(days=days)).strftime("%Y-%m-%d")

    # Абонементы со стоимостью в BYN
    memberships_data = [
        # (client_id, type_id, purchase_date, start_date, end_date, visits_total, visits_left, price BYN, status)
        (1, 3, rel_date(-60), rel_date(-60), rel_date(-30), 12, 0, 110.0, "completed"),
        (1, 3, rel_date(-10), rel_date(-10), rel_date(20), 12, 8, 110.0, "active"),
        (2, 5, rel_date(-45), rel_date(-45), rel_date(-15), 0, 0, 150.0, "completed"),
        (2, 5, rel_date(-14), rel_date(-14), rel_date(16), 0, 0, 150.0, "active"),
        (3, 6, rel_date(-40), rel_date(-40), rel_date(50), 0, 0, 390.0, "active"),
        (4, 2, rel_date(-28), rel_date(-28), rel_date(2), 8, 1, 75.0, "active"),
        (5, 7, rel_date(-100), rel_date(-100), rel_date(265), 0, 0, 1350.0, "active"),
        (6, 4, rel_date(-20), rel_date(-20), rel_date(10), 0, 0, 125.0, "active"),
        (7, 3, rel_date(-70), rel_date(-70), rel_date(-40), 12, 0, 110.0, "completed"),
        (7, 3, rel_date(-35), rel_date(-35), rel_date(-5), 12, 2, 110.0, "expired"),
        (8, 2, rel_date(-15), rel_date(-15), rel_date(15), 8, 6, 75.0, "active"),
        (9, 3, rel_date(-30), rel_date(-30), rel_date(0), 12, 0, 110.0, "completed"),
        (9, 3, rel_date(-2), rel_date(-2), rel_date(28), 12, 11, 110.0, "active"),
        (10, 5, rel_date(-50), rel_date(-50), rel_date(-20), 0, 0, 150.0, "completed"),
        (10, 5, rel_date(-15), rel_date(-15), rel_date(15), 0, 0, 150.0, "frozen"),
        (11, 1, rel_date(-5), rel_date(-5), rel_date(-4), 1, 0, 15.0, "completed"),
        (12, 3, rel_date(-12), rel_date(-12), rel_date(18), 12, 8, 110.0, "active"),
        (13, 4, rel_date(-18), rel_date(-18), rel_date(12), 0, 0, 125.0, "active"),
        (14, 2, rel_date(-20), rel_date(-20), rel_date(10), 8, 5, 75.0, "active"),
        (15, 3, rel_date(-50), rel_date(-50), rel_date(-20), 12, 12, 110.0, "expired"),
        (16, 5, rel_date(-8), rel_date(-8), rel_date(22), 0, 0, 150.0, "active"),
        (17, 6, rel_date(-100), rel_date(-100), rel_date(-10), 0, 0, 390.0, "completed"),
        (17, 6, rel_date(-9), rel_date(-9), rel_date(81), 0, 0, 390.0, "active"),
        (18, 3, rel_date(-7), rel_date(-7), rel_date(23), 12, 11, 110.0, "active"),
        (19, 1, rel_date(-2), rel_date(-2), rel_date(-1), 1, 0, 15.0, "completed"),
        (20, 2, rel_date(-14), rel_date(-14), rel_date(16), 8, 7, 75.0, "active"),
        (22, 5, rel_date(-40), rel_date(-40), rel_date(20), 0, 0, 150.0, "active")
    ]

    for cm_idx, cm in enumerate(memberships_data, start=1):
        sql_statements.append(
            f"INSERT INTO client_memberships (client_id, membership_type_id, purchase_date, start_date, end_date, visits_total, visits_left, purchase_price, status) "
            f"VALUES ({cm[0]}, {cm[1]}, '{cm[2]}', '{cm[3]}', '{cm[4]}', {cm[5]}, {cm[6]}, {cm[7]}, '{cm[8]}');"
        )
        ptype = random.choice(["card", "card", "cash", "online"])
        sql_statements.append(
            f"INSERT INTO payments (client_id, client_membership_id, payment_date, amount, payment_type, purpose) "
            f"VALUES ({cm[0]}, {cm_idx}, '{cm[2]} 11:30:00', {cm[7]}, '{ptype}', 'Оплата абонемента №{cm_idx}');"
        )

    male_lockers = list(range(1, 15))
    female_lockers = list(range(16, 30))

    # Past visits
    for day_offset in range(40, 0, -1):
        v_date = now - timedelta(days=day_offset)
        for _ in range(random.choice([1, 2])):
            cm_id = random.choice([1, 2, 3, 5, 6, 7, 8, 9, 11, 12, 13, 14, 16, 17, 18, 20])
            if cm_id in [1, 3, 5, 7, 9, 11, 13, 17]:
                l_id = random.choice(male_lockers)
            else:
                l_id = random.choice(female_lockers)
            
            entry_h = random.randint(8, 20)
            entry_m = random.choice([0, 15, 30, 45])
            duration = random.randint(60, 115)
            entry_time = v_date.replace(hour=entry_h, minute=entry_m, second=0).strftime("%Y-%m-%d %H:%M:%S")
            exit_time = (v_date.replace(hour=entry_h, minute=entry_m, second=0) + timedelta(minutes=duration)).strftime("%Y-%m-%d %H:%M:%S")

            sql_statements.append(
                f"INSERT INTO visits (client_membership_id, locker_id, entry_time, exit_time) "
                f"VALUES ({cm_id}, {l_id}, '{entry_time}', '{exit_time}');"
            )

    # Active visits currently in gym
    active_now = [
        (2, 1, (now - timedelta(minutes=45)).strftime("%Y-%m-%d %H:%M:%S"), 1),
        (4, 16, (now - timedelta(minutes=30)).strftime("%Y-%m-%d %H:%M:%S"), 16),
        (7, 3, (now - timedelta(minutes=20)).strftime("%Y-%m-%d %H:%M:%S"), 3),
        (17, 18, (now - timedelta(minutes=10)).strftime("%Y-%m-%d %H:%M:%S"), 18)
    ]
    for cm_id, l_id, ent_time, locker_db_id in active_now:
        sql_statements.append(
            f"INSERT INTO visits (client_membership_id, locker_id, entry_time, exit_time) "
            f"VALUES ({cm_id}, {l_id}, '{ent_time}', NULL);"
        )
        sql_statements.append(f"UPDATE lockers SET status = 'occupied' WHERE id = {locker_db_id};")

    # Персональные тренировки в BYN (35 - 55 BYN)
    training_data = [
        (1, 1, rel_date(-20), "10:00", 40.0, "completed", "Базовые упражнения со штангой"),
        (1, 1, rel_date(-13), "10:00", 40.0, "completed", "Жим лежа, разводка"),
        (2, 2, rel_date(-12), "18:00", 45.0, "completed", "Растяжка и осанка"),
        (3, 3, rel_date(-10), "19:00", 50.0, "completed", "Интервальная выносливость"),
        (4, 4, rel_date(-8), "17:00", 40.0, "completed", "Круговая тренировка на ноги"),
        (5, 5, rel_date(-7), "11:00", 55.0, "completed", "Техника становой тяги"),
        (6, 2, rel_date(-5), "18:30", 45.0, "completed", "МФР и растяжка"),
        (7, 1, rel_date(-4), "12:00", 40.0, "completed", "Силовой жим"),
        (8, 4, rel_date(-3), "19:00", 40.0, "completed", "Коррекция техники приседа"),
        (9, 3, rel_date(-2), "20:00", 50.0, "cancelled", "Клиент заболел, предупредил заранее"),
        (10, 2, rel_date(-1), "16:00", 45.0, "completed", "Оздоровительная гимнастика"),
        (12, 4, rel_date(-1), "18:00", 40.0, "completed", "Кардио + кор"),
        (13, 1, rel_date(1), "09:00", 40.0, "planned", "Утренняя силовая"),
        (14, 2, rel_date(2), "15:00", 45.0, "planned", "Пилатес на матах"),
        (16, 5, rel_date(3), "17:00", 55.0, "planned", "Приседания и гиперэкстензия"),
        (1, 1, rel_date(4), "10:00", 40.0, "planned", "Плановая тренировка"),
        (2, 2, rel_date(5), "18:00", 45.0, "planned", "Стретчинг"),
        (3, 3, rel_date(6), "19:00", 50.0, "planned", "Кроссфит WOD"),
        (5, 5, rel_date(7), "12:00", 55.0, "planned", "Тяжёлый силовой блок"),
        (8, 4, rel_date(8), "17:30", 40.0, "planned", "Фитнес-тренинг")
    ]

    for ts in training_data:
        note_str = f"'{ts[6]}'" if ts[6] else "NULL"
        sql_statements.append(
            f"INSERT INTO training_sessions (client_id, trainer_id, session_date, session_time, price, status, notes) "
            f"VALUES ({ts[0]}, {ts[1]}, '{ts[2]}', '{ts[3]}', {ts[4]}, '{ts[5]}', {note_str});"
        )
        if ts[5] == "completed":
            sql_statements.append(
                f"INSERT INTO payments (client_id, client_membership_id, payment_date, amount, payment_type, purpose) "
                f"VALUES ({ts[0]}, NULL, '{ts[2]} {ts[3]}:00', {ts[4]}, 'card', 'Оплата тренировки у тренера ID {ts[1]}');"
            )

    return "\n".join(sql_statements)

if __name__ == "__main__":
    sql_content = generate_seed()
    with open("database/seed_data.sql", "w", encoding="utf-8") as f:
        f.write(sql_content)
    print("seed_data.sql regenerated with Belarusian phones (+375) and BYN currency!")
