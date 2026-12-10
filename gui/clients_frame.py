import tkinter as tk
from tkinter import ttk, messagebox
import customtkinter as ctk
import re

class ClientsFrame(ctk.CTkFrame):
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

        self.btn_add = ctk.CTkButton(
            toolbar, text="Новый клиент", fg_color="#28a745", hover_color="#218838",
            font=ctk.CTkFont(weight="bold"), command=self._open_add_dialog
        )
        self.btn_add.pack(side="left", padx=(0, 10))

        self.btn_edit = ctk.CTkButton(
            toolbar, text="Редактировать", command=self._open_edit_dialog
        )
        self.btn_edit.pack(side="left", padx=(0, 10))

        self.btn_delete = ctk.CTkButton(
            toolbar, text="Удалить / В архив", fg_color="#d9534f", hover_color="#c9302c",
            command=self._handle_delete
        )
        self.btn_delete.pack(side="left", padx=(0, 15))

        self.btn_history = ctk.CTkButton(
            toolbar, text="История абонементов", fg_color="#6c757d", hover_color="#5a6268",
            command=self._open_client_history
        )
        self.btn_history.pack(side="left")

    def apply_role(self, perms):
        """Ограничивает операции добавления, правки и удаления клиентов согласно роли."""
        state = "normal" if perms.get("can_manage_clients", True) else "disabled"
        self.btn_add.configure(state=state)
        self.btn_edit.configure(state=state)
        self.btn_delete.configure(state=state)

    def _create_filter_bar(self):
        fbar = ctk.CTkFrame(self, fg_color="#1e1e1e", corner_radius=8)
        fbar.grid(row=1, column=0, sticky="ew", padx=15, pady=(0, 10))

        lbl_search = ctk.CTkLabel(fbar, text="Поиск (ФИО / Телефон):")
        lbl_search.pack(side="left", padx=(15, 5), pady=10)

        self.entry_search = ctk.CTkEntry(fbar, placeholder_text="ФИО или номер +375...", width=220)
        self.entry_search.pack(side="left", padx=(0, 15), pady=10)
        self.entry_search.bind("<KeyRelease>", lambda _: self.refresh_data())

        lbl_status = ctk.CTkLabel(fbar, text="Статус:")
        lbl_status.pack(side="left", padx=(5, 5), pady=10)

        self.cb_status = ctk.CTkComboBox(
            fbar, values=["Все клиенты", "Активные", "В архиве"],
            command=lambda _: self.refresh_data(), width=130
        )
        self.cb_status.set("Активные")
        self.cb_status.pack(side="left", padx=(0, 15), pady=10)

        lbl_sort = ctk.CTkLabel(fbar, text="Сортировка:")
        lbl_sort.pack(side="left", padx=(5, 5), pady=10)

        self.cb_sort = ctk.CTkComboBox(
            fbar, values=["Сначала новые", "По ФИО (А-Я)", "По дате рождения"],
            command=lambda _: self.refresh_data(), width=160
        )
        self.cb_sort.set("Сначала новые")
        self.cb_sort.pack(side="left", padx=(0, 15), pady=10)

        self.btn_reset = ctk.CTkButton(
            fbar, text="Сброс", width=80, fg_color="#444444", hover_color="#555555",
            command=self._reset_filters
        )
        self.btn_reset.pack(side="left", padx=(5, 15), pady=10)

    def _create_table(self):
        table_frame = ctk.CTkFrame(self)
        table_frame.grid(row=2, column=0, sticky="nsew", padx=15, pady=(0, 15))
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(0, weight=1)

        columns = ("id", "full_name", "phone", "email", "birth_date", "reg_date", "status", "notes")
        self.tree = ttk.Treeview(
            table_frame, columns=columns, show="headings", style="Modern.Treeview", selectmode="browse"
        )

        self.tree.heading("id", text="ID")
        self.tree.heading("full_name", text="ФИО Клиента")
        self.tree.heading("phone", text="Телефон")
        self.tree.heading("email", text="E-mail")
        self.tree.heading("birth_date", text="Дата рождения")
        self.tree.heading("reg_date", text="Дата регистрации")
        self.tree.heading("status", text="Статус")
        self.tree.heading("notes", text="Заметки")

        self.tree.column("id", width=50, anchor="center")
        self.tree.column("full_name", width=220, anchor="w")
        self.tree.column("phone", width=140, anchor="center")
        self.tree.column("email", width=160, anchor="w")
        self.tree.column("birth_date", width=110, anchor="center")
        self.tree.column("reg_date", width=120, anchor="center")
        self.tree.column("status", width=90, anchor="center")
        self.tree.column("notes", width=200, anchor="w")

        scrollbar_y = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar_y.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar_y.grid(row=0, column=1, sticky="ns")

    def _reset_filters(self):
        self.entry_search.delete(0, "end")
        self.cb_status.set("Все клиенты")
        self.cb_sort.set("Сначала новые")
        self.refresh_data()

    def refresh_data(self):
        search_text = self.entry_search.get().strip()
        status_mode = self.cb_status.get()
        sort_mode = self.cb_sort.get()

        conditions = []
        params = []

        if search_text:
            conditions.append("(full_name LIKE ? OR phone LIKE ?)")
            params.extend([f"%{search_text}%", f"%{search_text}%"])

        if status_mode == "Активные":
            conditions.append("is_active = 1")
        elif status_mode == "В архиве":
            conditions.append("is_active = 0")

        where_clause = " WHERE " + " AND ".join(conditions) if conditions else ""

        if sort_mode == "По ФИО (А-Я)":
            order_clause = " ORDER BY full_name ASC"
        elif sort_mode == "По дате рождения":
            order_clause = " ORDER BY birth_date ASC"
        else:
            order_clause = " ORDER BY registration_date DESC, id DESC"

        sql = f"""
            SELECT id, full_name, phone, COALESCE(email, '-') AS email_str,
                   COALESCE(birth_date, '-') AS birth_str, registration_date,
                   CASE is_active WHEN 1 THEN 'Активен' ELSE 'В архиве' END AS status_str,
                   COALESCE(notes, '') AS notes_str
            FROM clients
            {where_clause}
            {order_clause}
        """

        records = self.db.fetch_all(sql, params)

        for row in self.tree.get_children():
            self.tree.delete(row)

        for r in records:
            self.tree.insert("", "end", values=(
                r["id"], r["full_name"], r["phone"], r["email_str"],
                r["birth_str"], r["registration_date"], r["status_str"], r["notes_str"]
            ))

    def _open_add_dialog(self):
        dialog = ClientEditDialog(self, self.db, on_success=self.refresh_data)
        dialog.grab_set()

    def _open_edit_dialog(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Пожалуйста, выберите клиента для редактирования.")
            return

        client_id = self.tree.item(selected[0])["values"][0]
        client_data = self.db.fetch_one("SELECT * FROM clients WHERE id = ?", (client_id,))
        dialog = ClientEditDialog(self, self.db, client_data=client_data, on_success=self.refresh_data)
        dialog.grab_set()

    def _handle_delete(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Пожалуйста, выберите клиента из таблицы.")
            return

        client_id = self.tree.item(selected[0])["values"][0]
        client_name = self.tree.item(selected[0])["values"][1]

        if not messagebox.askyesno("Подтверждение", f"Вы уверены, что хотите удалить клиента:\n{client_name} (ID: {client_id})?"):
            return

        success, action, msg = self.db.delete_client_safe(client_id)
        if success:
            messagebox.showinfo("Успех", msg)
            self.refresh_data()
        elif action == "restricted":
            if messagebox.askyesno("Отказ СУБД (Целостность данных)", msg + "\n\nАрхивировать клиента прямо сейчас?"):
                self.db.execute_non_query("UPDATE clients SET is_active = 0 WHERE id = ?", (client_id,))
                messagebox.showinfo("Архивация", f"Клиент {client_name} успешно переведён в архив.")
                self.refresh_data()
        else:
            messagebox.showerror("Ошибка", msg)

    def _open_client_history(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Пожалуйста, выберите клиента для просмотра истории.")
            return

        client_id = self.tree.item(selected[0])["values"][0]
        client_name = self.tree.item(selected[0])["values"][1]
        dialog = ClientHistoryDialog(self, self.db, client_id, client_name)
        dialog.grab_set()


class ClientEditDialog(ctk.CTkToplevel):
    def __init__(self, parent, db_manager, client_data=None, on_success=None):
        super().__init__(parent)
        self.db = db_manager
        self.client_data = client_data
        self.on_success = on_success

        is_edit = client_data is not None
        self.title("Редактирование клиента" if is_edit else "Добавление нового клиента")
        self.geometry("480x480")
        self.resizable(False, False)
        self.transient(parent)

        self._build_ui()
        if is_edit:
            self._fill_data()

    def _build_ui(self):
        pad_x = 25
        title_text = "Редактирование карточки клиента" if self.client_data else "Регистрация нового клиента"
        lbl_title = ctk.CTkLabel(self, text=title_text, font=ctk.CTkFont(size=16, weight="bold"))
        lbl_title.pack(pady=(15, 10))

        ctk.CTkLabel(self, text="ФИО клиента *:", anchor="w").pack(fill="x", padx=pad_x, pady=(5, 2))
        self.entry_name = ctk.CTkEntry(self, placeholder_text="Иванов Иван Иванович")
        self.entry_name.pack(fill="x", padx=pad_x, pady=(0, 5))

        ctk.CTkLabel(self, text="Номер телефона * (+375...):", anchor="w").pack(fill="x", padx=pad_x, pady=(5, 2))
        self.entry_phone = ctk.CTkEntry(self, placeholder_text="+375291234567")
        self.entry_phone.pack(fill="x", padx=pad_x, pady=(0, 5))

        ctk.CTkLabel(self, text="Email:", anchor="w").pack(fill="x", padx=pad_x, pady=(5, 2))
        self.entry_email = ctk.CTkEntry(self, placeholder_text="example@mail.ru")
        self.entry_email.pack(fill="x", padx=pad_x, pady=(0, 5))

        ctk.CTkLabel(self, text="Дата рождения (ГГГГ-ММ-ДД):", anchor="w").pack(fill="x", padx=pad_x, pady=(5, 2))
        self.entry_birth = ctk.CTkEntry(self, placeholder_text="1995-05-20")
        self.entry_birth.pack(fill="x", padx=pad_x, pady=(0, 5))

        ctk.CTkLabel(self, text="Заметки / Особенности:", anchor="w").pack(fill="x", padx=pad_x, pady=(5, 2))
        self.entry_notes = ctk.CTkEntry(self, placeholder_text="Предпочтения, ограничения по здоровью...")
        self.entry_notes.pack(fill="x", padx=pad_x, pady=(0, 15))

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=pad_x, pady=(10, 15))

        btn_cancel = ctk.CTkButton(btn_frame, text="Отмена", fg_color="#555555", command=self.destroy)
        btn_cancel.pack(side="right", padx=(10, 0))

        btn_save = ctk.CTkButton(
            btn_frame, text="Сохранить", fg_color="#28a745", hover_color="#218838",
            command=self._save_client
        )
        btn_save.pack(side="right")

    def _fill_data(self):
        c = self.client_data
        self.entry_name.insert(0, c["full_name"])
        self.entry_phone.insert(0, c["phone"])
        if c["email"]:
            self.entry_email.insert(0, c["email"])
        if c["birth_date"]:
            self.entry_birth.insert(0, c["birth_date"])
        if c["notes"]:
            self.entry_notes.insert(0, c["notes"])

    def _save_client(self):
        name = self.entry_name.get().strip()
        phone = self.entry_phone.get().strip()
        email = self.entry_email.get().strip() or None
        birth = self.entry_birth.get().strip() or None
        notes = self.entry_notes.get().strip() or None

        if len(name) < 2:
            messagebox.showerror("Ошибка валидации", "ФИО должно содержать не менее 2 символов.")
            return

        if len(phone) < 7:
            messagebox.showerror("Ошибка валидации", "Укажите корректный номер телефона (напр. +375291234567).")
            return

        if email and not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            messagebox.showerror("Ошибка валидации", "Некорректный формат адреса электронной почты.")
            return

        if birth and not re.match(r"^\d{4}-\d{2}-\d{2}$", birth):
            messagebox.showerror("Ошибка валидации", "Дата рождения должна быть в формате ГГГГ-ММ-ДД (например, 1995-05-20).")
            return

        try:
            if self.client_data:
                self.db.execute_non_query("""
                    UPDATE clients 
                    SET full_name = ?, phone = ?, email = ?, birth_date = ?, notes = ?
                    WHERE id = ?
                """, (name, phone, email, birth, notes, self.client_data["id"]))
                messagebox.showinfo("Успех", "Данные клиента успешно обновлены.")
            else:
                self.db.execute_non_query("""
                    INSERT INTO clients (full_name, phone, email, birth_date, notes)
                    VALUES (?, ?, ?, ?, ?)
                """, (name, phone, email, birth, notes))
                messagebox.showinfo("Успех", "Новый клиент успешно зарегистрирован.")

            if self.on_success:
                self.on_success()
            self.destroy()
        except Exception as e:
            if "UNIQUE constraint failed: clients.phone" in str(e):
                messagebox.showerror("Ошибка целостности БД", "Клиент с таким номером телефона уже существует!")
            else:
                messagebox.showerror("Ошибка БД", str(e))


class ClientHistoryDialog(ctk.CTkToplevel):
    def __init__(self, parent, db_manager, client_id, client_name):
        super().__init__(parent)
        self.db = db_manager
        self.client_id = client_id

        self.title(f"История клиента: {client_name}")
        self.geometry("700x420")
        self.transient(parent)

        lbl = ctk.CTkLabel(self, text=f"История абонементов и оплат: {client_name}", font=ctk.CTkFont(size=14, weight="bold"))
        lbl.pack(pady=10)

        columns = ("id", "tariff", "dates", "visits", "price", "status")
        tree = ttk.Treeview(self, columns=columns, show="headings", style="Modern.Treeview", height=10)
        tree.heading("id", text="№")
        tree.heading("tariff", text="Тариф")
        tree.heading("dates", text="Срок действия")
        tree.heading("visits", text="Остаток визитов")
        tree.heading("price", text="Оплачено")
        tree.heading("status", text="Статус")

        tree.column("id", width=40, anchor="center")
        tree.column("tariff", width=160, anchor="w")
        tree.column("dates", width=180, anchor="center")
        tree.column("visits", width=100, anchor="center")
        tree.column("price", width=90, anchor="center")
        tree.column("status", width=90, anchor="center")
        tree.pack(fill="both", expand=True, padx=15, pady=10)

        sql = """
            SELECT cm.id, mt.name, cm.start_date || ' - ' || cm.end_date AS dates_str,
                   CASE cm.visits_total WHEN 0 THEN 'Безлимит' ELSE cm.visits_left || ' из ' || cm.visits_total END AS v_str,
                   cm.purchase_price || ' BYN' AS price_str, cm.status
            FROM client_memberships cm
            JOIN membership_types mt ON cm.membership_type_id = mt.id
            WHERE cm.client_id = ?
            ORDER BY cm.purchase_date DESC
        """
        for r in self.db.fetch_all(sql, (client_id,)):
            tree.insert("", "end", values=(r["id"], r["name"], r["dates_str"], r["v_str"], r["price_str"], r["status"]))
