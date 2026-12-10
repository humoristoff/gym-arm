import tkinter as tk
from tkinter import ttk, messagebox
import customtkinter as ctk
from datetime import datetime

class VisitsFrame(ctk.CTkFrame):
    def __init__(self, parent, db_manager):
        super().__init__(parent)
        self.db = db_manager

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self._create_header_stats()
        self._create_toolbar()
        self._create_table()
        self.refresh_data()

    def _create_header_stats(self):
        self.stats_frame = ctk.CTkFrame(self, fg_color="#1e1e1e", corner_radius=10)
        self.stats_frame.grid(row=0, column=0, sticky="ew", padx=15, pady=(15, 10))
        self.stats_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.lbl_in_gym = ctk.CTkLabel(
            self.stats_frame, text="В зале сейчас: 0 чел.",
            font=ctk.CTkFont(size=14, weight="bold"), text_color="#3b8ed0"
        )
        self.lbl_in_gym.grid(row=0, column=0, padx=15, pady=12)

        self.lbl_male_lockers = ctk.CTkLabel(
            self.stats_frame, text="Свободно мужских шкафчиков: 0",
            font=ctk.CTkFont(size=13), text_color="#a0c4ff"
        )
        self.lbl_male_lockers.grid(row=0, column=1, padx=15, pady=12)

        self.lbl_female_lockers = ctk.CTkLabel(
            self.stats_frame, text="Свободно женских шкафчиков: 0",
            font=ctk.CTkFont(size=13), text_color="#ffc6ff"
        )
        self.lbl_female_lockers.grid(row=0, column=2, padx=15, pady=12)

        self.btn_refresh = ctk.CTkButton(
            self.stats_frame, text="Обновить", width=100,
            command=self.refresh_data
        )
        self.btn_refresh.grid(row=0, column=3, padx=15, pady=12)

    def _create_toolbar(self):
        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.grid(row=1, column=0, sticky="ew", padx=15, pady=(0, 10))

        self.btn_entry = ctk.CTkButton(
            toolbar, text="Зарегистрировать вход", fg_color="#28a745", hover_color="#218838",
            font=ctk.CTkFont(weight="bold"), command=self._open_entry_dialog
        )
        self.btn_entry.pack(side="left", padx=(0, 10))

        self.btn_exit = ctk.CTkButton(
            toolbar, text="Зафиксировать выход", fg_color="#d9534f", hover_color="#c9302c",
            font=ctk.CTkFont(weight="bold"), command=self._handle_exit
        )
        self.btn_exit.pack(side="left", padx=(0, 20))

        lbl_filter = ctk.CTkLabel(toolbar, text="Режим отображения:")
        lbl_filter.pack(side="left", padx=(10, 5))

        self.view_mode = ctk.CTkComboBox(
            toolbar, values=["Только в зале сейчас", "Все визиты за сегодня", "Вся история посещений"],
            command=lambda _: self.refresh_data(), width=220
        )
        self.view_mode.set("Только в зале сейчас")
        self.view_mode.pack(side="left")

    def apply_role(self, perms):
        """Ограничивает операции регистрации входа/выхода в соответствии с правами роли."""
        state = "normal" if perms.get("can_manage_visits", True) else "disabled"
        self.btn_entry.configure(state=state)
        self.btn_exit.configure(state=state)

    def _create_table(self):
        table_frame = ctk.CTkFrame(self)
        table_frame.grid(row=2, column=0, sticky="nsew", padx=15, pady=(0, 15))
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(0, weight=1)

        columns = ("id", "client_name", "phone", "membership", "locker", "zone", "entry_time", "exit_time", "duration")
        self.tree = ttk.Treeview(
            table_frame, columns=columns, show="headings", style="Modern.Treeview", selectmode="browse"
        )

        self.tree.heading("id", text="№ Визита")
        self.tree.heading("client_name", text="ФИО Клиента")
        self.tree.heading("phone", text="Телефон")
        self.tree.heading("membership", text="Абонемент / Тариф")
        self.tree.heading("locker", text="Шкафчик")
        self.tree.heading("zone", text="Зона")
        self.tree.heading("entry_time", text="Время входа")
        self.tree.heading("exit_time", text="Время выхода")
        self.tree.heading("duration", text="Статус / В зале")

        self.tree.column("id", width=70, anchor="center")
        self.tree.column("client_name", width=220, anchor="w")
        self.tree.column("phone", width=120, anchor="center")
        self.tree.column("membership", width=180, anchor="w")
        self.tree.column("locker", width=80, anchor="center")
        self.tree.column("zone", width=90, anchor="center")
        self.tree.column("entry_time", width=140, anchor="center")
        self.tree.column("exit_time", width=140, anchor="center")
        self.tree.column("duration", width=110, anchor="center")

        scrollbar_y = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar_y.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar_y.grid(row=0, column=1, sticky="ns")

    def refresh_data(self):
        in_gym_count = self.db.fetch_one("SELECT COUNT(*) AS cnt FROM visits WHERE exit_time IS NULL")["cnt"]
        free_male = self.db.fetch_one("SELECT COUNT(*) AS cnt FROM lockers WHERE zone = 'male' AND status = 'free'")["cnt"]
        free_female = self.db.fetch_one("SELECT COUNT(*) AS cnt FROM lockers WHERE zone = 'female' AND status = 'free'")["cnt"]

        self.lbl_in_gym.configure(text=f"В зале сейчас: {in_gym_count} чел.")
        self.lbl_male_lockers.configure(text=f"Свободно мужских шкафчиков: {free_male}")
        self.lbl_female_lockers.configure(text=f"Свободно женских шкафчиков: {free_female}")

        mode = self.view_mode.get()
        if mode == "Только в зале сейчас":
            sql = """
                SELECT 
                    v.id, c.full_name, c.phone, mt.name AS m_name,
                    COALESCE('№' || l.locker_number, 'Без шкафчика') AS locker_info,
                    CASE l.zone WHEN 'male' THEN 'Мужская' WHEN 'female' THEN 'Женская' ELSE '-' END AS zone_str,
                    v.entry_time,
                    COALESCE(v.exit_time, '-') AS exit_time_str,
                    'В зале (' || CAST((strftime('%s', 'now', 'localtime') - strftime('%s', v.entry_time)) / 60 AS INTEGER) || ' мин)' AS duration_str
                FROM visits v
                JOIN client_memberships cm ON v.client_membership_id = cm.id
                JOIN clients c ON cm.client_id = c.id
                JOIN membership_types mt ON cm.membership_type_id = mt.id
                LEFT JOIN lockers l ON v.locker_id = l.id
                WHERE v.exit_time IS NULL
                ORDER BY v.entry_time DESC
            """
            params = ()
        elif mode == "Все визиты за сегодня":
            today_str = datetime.now().strftime("%Y-%m-%d")
            sql = """
                SELECT 
                    v.id, c.full_name, c.phone, mt.name AS m_name,
                    COALESCE('№' || l.locker_number, 'Без шкафчика') AS locker_info,
                    CASE l.zone WHEN 'male' THEN 'Мужская' WHEN 'female' THEN 'Женская' ELSE '-' END AS zone_str,
                    v.entry_time,
                    COALESCE(v.exit_time, '-') AS exit_time_str,
                    CASE 
                        WHEN v.exit_time IS NULL THEN 'В зале'
                        ELSE CAST(ROUND((julianday(v.exit_time) - julianday(v.entry_time)) * 24 * 60) AS INTEGER) || ' мин'
                    END AS duration_str
                FROM visits v
                JOIN client_memberships cm ON v.client_membership_id = cm.id
                JOIN clients c ON cm.client_id = c.id
                JOIN membership_types mt ON cm.membership_type_id = mt.id
                LEFT JOIN lockers l ON v.locker_id = l.id
                WHERE v.entry_time LIKE ?
                ORDER BY v.entry_time DESC
            """
            params = (f"{today_str}%",)
        else:
            sql = """
                SELECT 
                    v.id, c.full_name, c.phone, mt.name AS m_name,
                    COALESCE('№' || l.locker_number, 'Без шкафчика') AS locker_info,
                    CASE l.zone WHEN 'male' THEN 'Мужская' WHEN 'female' THEN 'Женская' ELSE '-' END AS zone_str,
                    v.entry_time,
                    COALESCE(v.exit_time, '-') AS exit_time_str,
                    CASE 
                        WHEN v.exit_time IS NULL THEN 'В зале'
                        ELSE CAST(ROUND((julianday(v.exit_time) - julianday(v.entry_time)) * 24 * 60) AS INTEGER) || ' мин'
                    END AS duration_str
                FROM visits v
                JOIN client_memberships cm ON v.client_membership_id = cm.id
                JOIN clients c ON cm.client_id = c.id
                JOIN membership_types mt ON cm.membership_type_id = mt.id
                LEFT JOIN lockers l ON v.locker_id = l.id
                ORDER BY v.entry_time DESC
                LIMIT 100
            """
            params = ()

        records = self.db.fetch_all(sql, params)

        for row in self.tree.get_children():
            self.tree.delete(row)

        for r in records:
            self.tree.insert("", "end", values=(
                r["id"], r["full_name"], r["phone"], r["m_name"],
                r["locker_info"], r["zone_str"], r["entry_time"],
                r["exit_time_str"], r["duration_str"]
            ))

    def _handle_exit(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Пожалуйста, выберите визит из таблицы для фиксации выхода.")
            return

        item = self.tree.item(selected[0])
        visit_id = item["values"][0]
        client_name = item["values"][1]
        exit_time = item["values"][7]

        if exit_time != "-":
            messagebox.showinfo("Информация", f"Клиент {client_name} уже покинул зал ранее.")
            return

        if messagebox.askyesno("Подтверждение", f"Зафиксировать выход клиента:\n{client_name}\nи освободить шкафчик?"):
            success, msg = self.db.register_exit_transaction(visit_id)
            if success:
                messagebox.showinfo("Успех", msg)
                self.refresh_data()
            else:
                messagebox.showerror("Ошибка транзакции", msg)

    def _open_entry_dialog(self):
        dialog = EntryDialog(self, self.db, on_success=self.refresh_data)
        dialog.grab_set()


class EntryDialog(ctk.CTkToplevel):
    def __init__(self, parent, db_manager, on_success):
        super().__init__(parent)
        self.db = db_manager
        self.on_success = on_success

        self.title("Регистрация входа клиента")
        self.geometry("520x460")
        self.resizable(False, False)
        self.transient(parent)

        self._build_ui()
        self._load_clients()

    def _build_ui(self):
        pad_x = 25

        lbl_title = ctk.CTkLabel(self, text="Оформление входа в тренажёрный зал", font=ctk.CTkFont(size=16, weight="bold"))
        lbl_title.pack(pady=(20, 15))

        lbl_c = ctk.CTkLabel(self, text="Выберите клиента (с активным абонементом):", anchor="w")
        lbl_c.pack(fill="x", padx=pad_x, pady=(5, 2))

        self.cb_clients = ctk.CTkComboBox(self, width=460, command=self._on_client_selected)
        self.cb_clients.pack(padx=pad_x, pady=(0, 10))

        self.lbl_membership_info = ctk.CTkLabel(
            self, text="Информация об абонементе: выберите клиента",
            font=ctk.CTkFont(size=12, slant="italic"), text_color="#aaaaaa", justify="left", anchor="w"
        )
        self.lbl_membership_info.pack(fill="x", padx=pad_x, pady=(0, 15))

        lbl_zone = ctk.CTkLabel(self, text="Зона раздевалки:", anchor="w")
        lbl_zone.pack(fill="x", padx=pad_x, pady=(5, 2))

        self.zone_var = ctk.StringVar(value="male")
        zone_frame = ctk.CTkFrame(self, fg_color="transparent")
        zone_frame.pack(fill="x", padx=pad_x, pady=(0, 10))

        rb_male = ctk.CTkRadioButton(zone_frame, text="Мужская раздевалка", variable=self.zone_var, value="male", command=self._load_lockers)
        rb_male.pack(side="left", padx=(0, 20))

        rb_female = ctk.CTkRadioButton(zone_frame, text="Женская раздевалка", variable=self.zone_var, value="female", command=self._load_lockers)
        rb_female.pack(side="left")

        lbl_lock = ctk.CTkLabel(self, text="Свободный шкафчик:", anchor="w")
        lbl_lock.pack(fill="x", padx=pad_x, pady=(5, 2))

        self.cb_lockers = ctk.CTkComboBox(self, width=460)
        self.cb_lockers.pack(padx=pad_x, pady=(0, 20))

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=pad_x, pady=(10, 20))

        btn_cancel = ctk.CTkButton(btn_frame, text="Отмена", fg_color="#555555", command=self.destroy)
        btn_cancel.pack(side="right", padx=(10, 0))

        btn_confirm = ctk.CTkButton(
            btn_frame, text="Зарегистрировать вход", fg_color="#28a745", hover_color="#218838",
            command=self._confirm_entry
        )
        btn_confirm.pack(side="right")

    def _load_clients(self):
        sql = """
            SELECT cm.id AS membership_id, c.id AS client_id, c.full_name, c.phone, mt.name AS m_name,
                   cm.end_date, cm.visits_left, cm.visits_total
            FROM client_memberships cm
            JOIN clients c ON cm.client_id = c.id
            JOIN membership_types mt ON cm.membership_type_id = mt.id
            WHERE cm.status = 'active'
            ORDER BY c.full_name ASC
        """
        self.memberships = self.db.fetch_all(sql)

        if not self.memberships:
            self.cb_clients.configure(values=["Нет клиентов с активными абонементами"])
            self.cb_clients.set("Нет клиентов с активными абонементами")
            return

        client_labels = [f"{m['full_name']} ({m['phone']}) - [{m['m_name']}]" for m in self.memberships]
        self.cb_clients.configure(values=client_labels)
        self.cb_clients.set(client_labels[0])
        self._on_client_selected(client_labels[0])

    def _on_client_selected(self, selected_label):
        idx = self.cb_clients.cget("values").index(selected_label)
        if idx >= 0 and idx < len(self.memberships):
            m = self.memberships[idx]
            v_left_str = "Безлимит" if m["visits_total"] == 0 else f"{m['visits_left']} из {m['visits_total']}"
            self.lbl_membership_info.configure(
                text=f"Тариф: {m['m_name']} | Действует до: {m['end_date']} | Остаток визитов: {v_left_str}"
            )
            self._load_lockers()

    def _load_lockers(self):
        zone = self.zone_var.get()
        sql = "SELECT id, locker_number FROM lockers WHERE zone = ? AND status = 'free' ORDER BY locker_number ASC"
        self.lockers = self.db.fetch_all(sql, (zone,))

        if not self.lockers:
            self.cb_lockers.configure(values=["Нет свободных шкафчиков!"])
            self.cb_lockers.set("Нет свободных шкафчиков!")
        else:
            options = [f"Шкафчик №{l['locker_number']}" for l in self.lockers]
            self.cb_lockers.configure(values=options)
            self.cb_lockers.set(options[0])

    def _confirm_entry(self):
        selected_client_str = self.cb_clients.get()
        if not hasattr(self, "memberships") or not self.memberships:
            messagebox.showerror("Ошибка", "Нет доступных абонементов.")
            return

        idx = self.cb_clients.cget("values").index(selected_client_str)
        m = self.memberships[idx]

        if not hasattr(self, "lockers") or not self.lockers:
            messagebox.showerror("Ошибка", "В выбранной раздевалке нет свободных шкафчиков!")
            return

        locker_idx = self.cb_lockers.cget("values").index(self.cb_lockers.get())
        locker = self.lockers[locker_idx]

        success, msg = self.db.register_entry_transaction(
            client_membership_id=m["membership_id"],
            locker_id=locker["id"]
        )

        if success:
            messagebox.showinfo("Успех", msg)
            self.on_success()
            self.destroy()
        else:
            messagebox.showerror("Отказ операции (Транзакция)", msg)
