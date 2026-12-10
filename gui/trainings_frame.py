import tkinter as tk
from tkinter import ttk, messagebox
import customtkinter as ctk
from datetime import datetime

class TrainingsFrame(ctk.CTkFrame):
    def __init__(self, parent, db_manager):
        super().__init__(parent)
        self.db = db_manager

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self._create_toolbar()
        self._create_filter_bar()
        self._create_table()
        self.refresh_data()

    def _create_toolbar(self):
        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.grid(row=0, column=0, sticky="ew", padx=15, pady=(15, 10))

        self.btn_book = ctk.CTkButton(
            toolbar, text="Записать на тренировку", fg_color="#28a745", hover_color="#218838",
            font=ctk.CTkFont(weight="bold"), command=self._open_book_dialog
        )
        self.btn_book.pack(side="left", padx=(0, 10))

        self.btn_complete = ctk.CTkButton(
            toolbar, text="Отметить проведение", fg_color="#17a2b8", hover_color="#138496",
            command=self._handle_complete
        )
        self.btn_complete.pack(side="left", padx=(0, 10))

        self.btn_cancel = ctk.CTkButton(
            toolbar, text="Отменить запись", fg_color="#ffc107", hover_color="#e0a800", text_color="#000000",
            command=self._handle_cancel
        )
        self.btn_cancel.pack(side="left", padx=(0, 10))

        self.btn_delete = ctk.CTkButton(
            toolbar, text="Удалить отменённую", fg_color="#d9534f", hover_color="#c9302c",
            command=self._handle_delete_cancelled
        )
        self.btn_delete.pack(side="left")

    def apply_role(self, perms):
        """Ограничивает удаление отменённых тренировок в соответствии с правами роли."""
        state = "normal" if perms.get("can_delete_training", True) else "disabled"
        self.btn_delete.configure(state=state)

    def _create_filter_bar(self):
        fbar = ctk.CTkFrame(self, fg_color="#1e1e1e", corner_radius=8)
        fbar.grid(row=1, column=0, sticky="ew", padx=15, pady=(0, 10))

        lbl_search = ctk.CTkLabel(fbar, text="Поиск:")
        lbl_search.pack(side="left", padx=(15, 5), pady=10)

        self.entry_search = ctk.CTkEntry(fbar, placeholder_text="ФИО клиента или тренера...", width=200)
        self.entry_search.pack(side="left", padx=(0, 15), pady=10)
        self.entry_search.bind("<KeyRelease>", lambda _: self.refresh_data())

        lbl_status = ctk.CTkLabel(fbar, text="Статус:")
        lbl_status.pack(side="left", padx=(5, 5), pady=10)

        self.cb_status = ctk.CTkComboBox(
            fbar, values=["Все статусы", "Запланирована (planned)", "Проведена (completed)", "Отменена (cancelled)"],
            command=lambda _: self.refresh_data(), width=200
        )
        self.cb_status.set("Все статусы")
        self.cb_status.pack(side="left", padx=(0, 15), pady=10)

        lbl_tr = ctk.CTkLabel(fbar, text="Тренер:")
        lbl_tr.pack(side="left", padx=(5, 5), pady=10)

        self.cb_trainer = ctk.CTkComboBox(fbar, values=["Все тренеры"], command=lambda _: self.refresh_data(), width=180)
        self.cb_trainer.pack(side="left", padx=(0, 15), pady=10)
        self._load_trainers_filter()

        btn_reset = ctk.CTkButton(
            fbar, text="Сброс", width=80, fg_color="#444444", hover_color="#555555",
            command=self._reset_filters
        )
        btn_reset.pack(side="left", padx=(5, 15), pady=10)

    def _load_trainers_filter(self):
        trainers = self.db.fetch_all("SELECT full_name FROM trainers ORDER BY full_name ASC")
        names = ["Все тренеры"] + [t["full_name"] for t in trainers]
        self.cb_trainer.configure(values=names)
        self.cb_trainer.set("Все тренеры")

    def _create_table(self):
        table_frame = ctk.CTkFrame(self)
        table_frame.grid(row=2, column=0, sticky="nsew", padx=15, pady=(0, 15))
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(0, weight=1)

        columns = ("id", "date", "time", "client", "phone", "trainer", "spec", "price", "status", "notes")
        self.tree = ttk.Treeview(
            table_frame, columns=columns, show="headings", style="Modern.Treeview", selectmode="browse"
        )

        self.tree.heading("id", text="ID")
        self.tree.heading("date", text="Дата")
        self.tree.heading("time", text="Время")
        self.tree.heading("client", text="Клиент")
        self.tree.heading("phone", text="Телефон")
        self.tree.heading("trainer", text="Тренер")
        self.tree.heading("spec", text="Специализация")
        self.tree.heading("price", text="Стоимость (BYN)")
        self.tree.heading("status", text="Статус")
        self.tree.heading("notes", text="Заметки")

        self.tree.column("id", width=40, anchor="center")
        self.tree.column("date", width=95, anchor="center")
        self.tree.column("time", width=70, anchor="center")
        self.tree.column("client", width=180, anchor="w")
        self.tree.column("phone", width=130, anchor="center")
        self.tree.column("trainer", width=180, anchor="w")
        self.tree.column("spec", width=170, anchor="w")
        self.tree.column("price", width=110, anchor="center")
        self.tree.column("status", width=110, anchor="center")
        self.tree.column("notes", width=180, anchor="w")

        scrollbar_y = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar_y.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar_y.grid(row=0, column=1, sticky="ns")

    def _reset_filters(self):
        self.entry_search.delete(0, "end")
        self.cb_status.set("Все статусы")
        self.cb_trainer.set("Все тренеры")
        self.refresh_data()

    def refresh_data(self):
        search_text = self.entry_search.get().strip()
        status_val = self.cb_status.get()
        trainer_val = self.cb_trainer.get()

        conditions = []
        params = []

        if search_text:
            conditions.append("(c.full_name LIKE ? OR t.full_name LIKE ?)")
            params.extend([f"%{search_text}%", f"%{search_text}%"])

        if "planned" in status_val:
            conditions.append("ts.status = 'planned'")
        elif "completed" in status_val:
            conditions.append("ts.status = 'completed'")
        elif "cancelled" in status_val:
            conditions.append("ts.status = 'cancelled'")

        if trainer_val != "Все тренеры":
            conditions.append("t.full_name = ?")
            params.append(trainer_val)

        where_clause = " WHERE " + " AND ".join(conditions) if conditions else ""

        sql = f"""
            SELECT ts.id, ts.session_date, ts.session_time, c.full_name AS client_name, c.phone AS client_phone,
                   t.full_name AS trainer_name, t.specialization, ts.price || ' BYN' AS price_str,
                   CASE ts.status
                       WHEN 'planned' THEN 'Запланирована'
                       WHEN 'completed' THEN 'Проведена'
                       WHEN 'cancelled' THEN 'Отменена'
                       ELSE ts.status
                   END AS status_ru,
                   COALESCE(ts.notes, '') AS notes_str
            FROM training_sessions ts
            JOIN clients c ON ts.client_id = c.id
            JOIN trainers t ON ts.trainer_id = t.id
            {where_clause}
            ORDER BY ts.session_date DESC, ts.session_time DESC
        """

        records = self.db.fetch_all(sql, params)

        for row in self.tree.get_children():
            self.tree.delete(row)

        for r in records:
            self.tree.insert("", "end", values=(
                r["id"], r["session_date"], r["session_time"], r["client_name"],
                r["client_phone"], r["trainer_name"], r["specialization"],
                r["price_str"], r["status_ru"], r["notes_str"]
            ))

    def _open_book_dialog(self):
        dialog = BookTrainingDialog(self, self.db, on_success=self.refresh_data)
        dialog.grab_set()

    def _handle_complete(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Пожалуйста, выберите тренировку из таблицы.")
            return

        item = self.tree.item(selected[0])
        session_id = item["values"][0]
        status_ru = item["values"][8]

        if status_ru != "Запланирована":
            messagebox.showwarning("Внимание", f"Провести можно только тренировку со статусом 'Запланирована'. Текущий статус: {status_ru}")
            return

        if messagebox.askyesno("Проведение тренировки", f"Подтвердить завершение тренировки №{session_id} и провести оплату в кассу?"):
            session = self.db.fetch_one("SELECT * FROM training_sessions WHERE id = ?", (session_id,))
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            conn = self.db.get_connection()
            try:
                conn.execute("BEGIN IMMEDIATE TRANSACTION;")
                cursor = conn.cursor()
                cursor.execute("UPDATE training_sessions SET status = 'completed' WHERE id = ?", (session_id,))
                cursor.execute("""
                    INSERT INTO payments (client_id, client_membership_id, payment_date, amount, payment_type, purpose)
                    VALUES (?, NULL, ?, ?, 'card', ?)
                """, (session["client_id"], now_str, session["price"], f"Оплата индивидуальной тренировки №{session_id}"))
                conn.commit()
                messagebox.showinfo("Успех", "Тренировка отмечена как проведённая, оплата зафиксирована.")
                self.refresh_data()
            except Exception as e:
                conn.rollback()
                messagebox.showerror("Ошибка", str(e))
            finally:
                conn.close()

    def _handle_cancel(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Пожалуйста, выберите тренировку для отмены.")
            return

        item = self.tree.item(selected[0])
        session_id = item["values"][0]
        status_ru = item["values"][8]

        if status_ru != "Запланирована":
            messagebox.showwarning("Внимание", f"Отменить можно только запланированную тренировку. Текущий статус: {status_ru}")
            return

        if messagebox.askyesno("Отмена тренировки", f"Вы уверены, что хотите отменить тренировку №{session_id}?"):
            self.db.execute_non_query("UPDATE training_sessions SET status = 'cancelled' WHERE id = ?", (session_id,))
            messagebox.showinfo("Успех", "Запись на тренировку отменена.")
            self.refresh_data()

    def _handle_delete_cancelled(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Пожалуйста, выберите отменённую тренировку для удаления.")
            return

        item = self.tree.item(selected[0])
        session_id = item["values"][0]
        status_ru = item["values"][8]

        if status_ru != "Отменена":
            messagebox.showerror("Запрет СУБД", "По правилам предметной области можно удалять только тренировки со статусом 'Отменена'. Проведённые и запланированные тренировки удалять запрещено.")
            return

        if messagebox.askyesno("Удаление", f"Удалить запись об отменённой тренировке №{session_id}?"):
            self.db.execute_non_query("DELETE FROM training_sessions WHERE id = ? AND status = 'cancelled'", (session_id,))
            messagebox.showinfo("Успех", "Запись успешно удалена.")
            self.refresh_data()


class BookTrainingDialog(ctk.CTkToplevel):
    def __init__(self, parent, db_manager, on_success):
        super().__init__(parent)
        self.db = db_manager
        self.on_success = on_success

        self.title("Запись на персональную тренировку")
        self.geometry("520x480")
        self.resizable(False, False)
        self.transient(parent)

        self._build_ui()
        self._load_data()

    def _build_ui(self):
        pad_x = 25
        ctk.CTkLabel(self, text="Запись клиента к тренеру", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(15, 10))

        ctk.CTkLabel(self, text="Клиент *:", anchor="w").pack(fill="x", padx=pad_x, pady=(5, 2))
        self.cb_client = ctk.CTkComboBox(self, width=460)
        self.cb_client.pack(padx=pad_x, pady=(0, 10))

        ctk.CTkLabel(self, text="Тренер *:", anchor="w").pack(fill="x", padx=pad_x, pady=(5, 2))
        self.cb_trainer = ctk.CTkComboBox(self, width=460)
        self.cb_trainer.pack(padx=pad_x, pady=(0, 10))

        time_frame = ctk.CTkFrame(self, fg_color="transparent")
        time_frame.pack(fill="x", padx=pad_x, pady=(5, 10))
        time_frame.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(time_frame, text="Дата (ГГГГ-ММ-ДД) *:", anchor="w").grid(row=0, column=0, sticky="w", padx=(0, 10))
        self.entry_date = ctk.CTkEntry(time_frame, width=200)
        self.entry_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.entry_date.grid(row=1, column=0, sticky="w", padx=(0, 10))

        ctk.CTkLabel(time_frame, text="Время (ЧЧ:ММ) *:", anchor="w").grid(row=0, column=1, sticky="w")
        self.cb_time = ctk.CTkComboBox(time_frame, values=["09:00", "10:00", "11:00", "12:00", "14:00", "15:00", "16:00", "17:00", "18:00", "19:00", "20:00"], width=200)
        self.cb_time.set("18:00")
        self.cb_time.grid(row=1, column=1, sticky="w")

        ctk.CTkLabel(self, text="Стоимость занятия (BYN) *:", anchor="w").pack(fill="x", padx=pad_x, pady=(5, 2))
        self.entry_price = ctk.CTkEntry(self, width=460)
        self.entry_price.insert(0, "45")
        self.entry_price.pack(padx=pad_x, pady=(0, 10))

        ctk.CTkLabel(self, text="Тема тренировки / Примечания:", anchor="w").pack(fill="x", padx=pad_x, pady=(5, 2))
        self.entry_notes = ctk.CTkEntry(self, width=460, placeholder_text="Спина и плечи, разминка...")
        self.entry_notes.pack(padx=pad_x, pady=(0, 15))

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=pad_x, pady=(10, 15))

        btn_cancel = ctk.CTkButton(btn_frame, text="Отмена", fg_color="#555555", command=self.destroy)
        btn_cancel.pack(side="right", padx=(10, 0))

        btn_save = ctk.CTkButton(
            btn_frame, text="Записать", fg_color="#28a745", hover_color="#218838",
            command=self._confirm_booking
        )
        btn_save.pack(side="right")

    def _load_data(self):
        self.clients = self.db.fetch_all("SELECT id, full_name, phone FROM clients WHERE is_active = 1 ORDER BY full_name ASC")
        if self.clients:
            opts = [f"{c['full_name']} ({c['phone']})" for c in self.clients]
            self.cb_client.configure(values=opts)
            self.cb_client.set(opts[0])

        self.trainers = self.db.fetch_all("SELECT id, full_name, specialization FROM trainers WHERE is_active = 1 ORDER BY full_name ASC")
        if self.trainers:
            opts = [f"{t['full_name']} ({t['specialization']})" for t in self.trainers]
            self.cb_trainer.configure(values=opts)
            self.cb_trainer.set(opts[0])

    def _confirm_booking(self):
        if not hasattr(self, "clients") or not self.clients:
            messagebox.showerror("Ошибка", "Нет активных клиентов.")
            return

        c_idx = self.cb_client.cget("values").index(self.cb_client.get())
        client = self.clients[c_idx]

        t_idx = self.cb_trainer.cget("values").index(self.cb_trainer.get())
        trainer = self.trainers[t_idx]

        date_str = self.entry_date.get().strip()
        time_str = self.cb_time.get().strip()
        price_str = self.entry_price.get().strip()
        notes = self.entry_notes.get().strip() or None

        try:
            price = float(price_str)
            if price < 0:
                raise ValueError("Стоимость не может быть отрицательной.")
        except Exception:
            messagebox.showerror("Ошибка", "Некорректная сумма стоимости тренировки.")
            return

        existing = self.db.fetch_one("""
            SELECT id FROM training_sessions 
            WHERE trainer_id = ? AND session_date = ? AND session_time = ? AND status = 'planned'
        """, (trainer["id"], date_str, time_str))

        if existing:
            messagebox.showerror("Конфликт расписания", f"У тренера {trainer['full_name']} на {date_str} в {time_str} уже запланирована другая тренировка.")
            return

        self.db.execute_non_query("""
            INSERT INTO training_sessions (client_id, trainer_id, session_date, session_time, price, status, notes)
            VALUES (?, ?, ?, ?, ?, 'planned', ?)
        """, (client["id"], trainer["id"], date_str, time_str, price, notes))

        messagebox.showinfo("Успех", f"Тренировка успешно запланирована к {trainer['full_name']} на {date_str} {time_str}.")
        if self.on_success:
            self.on_success()
        self.destroy()
