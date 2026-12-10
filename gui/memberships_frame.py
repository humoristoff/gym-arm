import tkinter as tk
from tkinter import ttk, messagebox
import customtkinter as ctk
from datetime import datetime, timedelta

class MembershipsFrame(ctk.CTkFrame):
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

        self.btn_sell = ctk.CTkButton(
            toolbar, text="Оформить абонемент", fg_color="#28a745", hover_color="#218838",
            font=ctk.CTkFont(weight="bold"), command=self._open_sell_dialog
        )
        self.btn_sell.pack(side="left", padx=(0, 10))

        self.btn_freeze = ctk.CTkButton(
            toolbar, text="Заморозить", fg_color="#17a2b8", hover_color="#138496",
            command=self._handle_freeze
        )
        self.btn_freeze.pack(side="left", padx=(0, 10))

        self.btn_unfreeze = ctk.CTkButton(
            toolbar, text="Разморозить", fg_color="#ffc107", hover_color="#e0a800", text_color="#000000",
            command=self._handle_unfreeze
        )
        self.btn_unfreeze.pack(side="left")

    def apply_role(self, perms):
        """Ограничивает продажу и заморозку абонементов согласно правам роли."""
        state = "normal" if perms.get("can_sell_membership", True) else "disabled"
        self.btn_sell.configure(state=state)
        self.btn_freeze.configure(state=state)
        self.btn_unfreeze.configure(state=state)

    def _create_filter_bar(self):
        fbar = ctk.CTkFrame(self, fg_color="#1e1e1e", corner_radius=8)
        fbar.grid(row=1, column=0, sticky="ew", padx=15, pady=(0, 10))

        lbl_search = ctk.CTkLabel(fbar, text="Клиент:")
        lbl_search.pack(side="left", padx=(15, 5), pady=10)

        self.entry_search = ctk.CTkEntry(fbar, placeholder_text="ФИО или номер +375...", width=180)
        self.entry_search.pack(side="left", padx=(0, 15), pady=10)
        self.entry_search.bind("<KeyRelease>", lambda _: self.refresh_data())

        lbl_status = ctk.CTkLabel(fbar, text="Статус:")
        lbl_status.pack(side="left", padx=(5, 5), pady=10)

        self.cb_status = ctk.CTkComboBox(
            fbar, values=["Все статусы", "Активные (active)", "Замороженные (frozen)", "Истёкшие (expired)", "Завершённые (completed)"],
            command=lambda _: self.refresh_data(), width=190
        )
        self.cb_status.set("Активные (active)")
        self.cb_status.pack(side="left", padx=(0, 15), pady=10)

        lbl_tariff = ctk.CTkLabel(fbar, text="Тариф:")
        lbl_tariff.pack(side="left", padx=(5, 5), pady=10)

        self.cb_tariff = ctk.CTkComboBox(
            fbar, values=["Все тарифы"], command=lambda _: self.refresh_data(), width=180
        )
        self.cb_tariff.pack(side="left", padx=(0, 15), pady=10)
        self._load_tariffs_filter()

        btn_reset = ctk.CTkButton(
            fbar, text="Сброс", width=80, fg_color="#444444", hover_color="#555555",
            command=self._reset_filters
        )
        btn_reset.pack(side="left", padx=(5, 15), pady=10)

    def _load_tariffs_filter(self):
        types = self.db.fetch_all("SELECT name FROM membership_types ORDER BY id ASC")
        names = ["Все тарифы"] + [t["name"] for t in types]
        self.cb_tariff.configure(values=names)
        self.cb_tariff.set("Все тарифы")

    def _create_table(self):
        table_frame = ctk.CTkFrame(self)
        table_frame.grid(row=2, column=0, sticky="nsew", padx=15, pady=(0, 15))
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(0, weight=1)

        columns = ("id", "client_name", "phone", "tariff", "dates", "visits", "price", "status")
        self.tree = ttk.Treeview(
            table_frame, columns=columns, show="headings", style="Modern.Treeview", selectmode="browse"
        )

        self.tree.heading("id", text="ID")
        self.tree.heading("client_name", text="ФИО Клиента")
        self.tree.heading("phone", text="Телефон")
        self.tree.heading("tariff", text="Тариф абонемента")
        self.tree.heading("dates", text="Срок действия (Начало - Конец)")
        self.tree.heading("visits", text="Остаток визитов")
        self.tree.heading("price", text="Стоимость (BYN)")
        self.tree.heading("status", text="Статус")

        self.tree.column("id", width=50, anchor="center")
        self.tree.column("client_name", width=200, anchor="w")
        self.tree.column("phone", width=130, anchor="center")
        self.tree.column("tariff", width=180, anchor="w")
        self.tree.column("dates", width=200, anchor="center")
        self.tree.column("visits", width=120, anchor="center")
        self.tree.column("price", width=110, anchor="center")
        self.tree.column("status", width=110, anchor="center")

        scrollbar_y = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar_y.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar_y.grid(row=0, column=1, sticky="ns")

    def _reset_filters(self):
        self.entry_search.delete(0, "end")
        self.cb_status.set("Все статусы")
        self.cb_tariff.set("Все тарифы")
        self.refresh_data()

    def refresh_data(self):
        search_text = self.entry_search.get().strip()
        status_val = self.cb_status.get()
        tariff_val = self.cb_tariff.get()

        conditions = []
        params = []

        if search_text:
            conditions.append("(c.full_name LIKE ? OR c.phone LIKE ?)")
            params.extend([f"%{search_text}%", f"%{search_text}%"])

        if "active" in status_val:
            conditions.append("cm.status = 'active'")
        elif "frozen" in status_val:
            conditions.append("cm.status = 'frozen'")
        elif "expired" in status_val:
            conditions.append("cm.status = 'expired'")
        elif "completed" in status_val:
            conditions.append("cm.status = 'completed'")

        if tariff_val != "Все тарифы":
            conditions.append("mt.name = ?")
            params.append(tariff_val)

        where_clause = " WHERE " + " AND ".join(conditions) if conditions else ""

        sql = f"""
            SELECT cm.id, c.full_name, c.phone, mt.name AS tariff_name,
                   cm.start_date || ' — ' || cm.end_date AS dates_str,
                   CASE cm.visits_total WHEN 0 THEN 'Безлимит' ELSE cm.visits_left || ' из ' || cm.visits_total END AS visits_str,
                   cm.purchase_price || ' BYN' AS price_str,
                   CASE cm.status
                       WHEN 'active' THEN 'Активен'
                       WHEN 'frozen' THEN 'Заморожен'
                       WHEN 'expired' THEN 'Истёк'
                       WHEN 'completed' THEN 'Завершён'
                       ELSE cm.status
                   END AS status_ru
            FROM client_memberships cm
            JOIN clients c ON cm.client_id = c.id
            JOIN membership_types mt ON cm.membership_type_id = mt.id
            {where_clause}
            ORDER BY cm.purchase_date DESC, cm.id DESC
        """

        records = self.db.fetch_all(sql, params)

        for row in self.tree.get_children():
            self.tree.delete(row)

        for r in records:
            self.tree.insert("", "end", values=(
                r["id"], r["full_name"], r["phone"], r["tariff_name"],
                r["dates_str"], r["visits_str"], r["price_str"], r["status_ru"]
            ))

    def _open_sell_dialog(self):
        dialog = SellMembershipDialog(self, self.db, on_success=self.refresh_data)
        dialog.grab_set()

    def _handle_freeze(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Пожалуйста, выберите абонемент из таблицы для заморозки.")
            return

        item = self.tree.item(selected[0])
        membership_id = item["values"][0]
        status_ru = item["values"][7]

        if status_ru != "Активен":
            messagebox.showwarning("Внимание", f"Заморозить можно только активный абонемент. Текущий статус: {status_ru}")
            return

        dialog = FreezeDialog(self, self.db, membership_id, on_success=self.refresh_data)
        dialog.grab_set()

    def _handle_unfreeze(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Пожалуйста, выберите абонемент из таблицы для разморозки.")
            return

        item = self.tree.item(selected[0])
        membership_id = item["values"][0]
        status_ru = item["values"][7]

        if status_ru != "Заморожен":
            messagebox.showwarning("Внимание", f"Разморозить можно только абонемент со статусом 'Заморожен'. Текущий статус: {status_ru}")
            return

        if messagebox.askyesno("Разморозка", f"Разморозить абонемент №{membership_id} и вернуть ему статус 'Активен'?"):
            self.db.execute_non_query("UPDATE client_memberships SET status = 'active' WHERE id = ?", (membership_id,))
            messagebox.showinfo("Успех", f"Абонемент №{membership_id} успешно разморожен.")
            self.refresh_data()


class SellMembershipDialog(ctk.CTkToplevel):
    def __init__(self, parent, db_manager, on_success):
        super().__init__(parent)
        self.db = db_manager
        self.on_success = on_success

        self.title("Оформление и продажа абонемента")
        self.geometry("540x500")
        self.resizable(False, False)
        self.transient(parent)

        self._build_ui()
        self._load_clients()
        self._load_tariffs()

    def _build_ui(self):
        pad_x = 25
        lbl_title = ctk.CTkLabel(self, text="Оформление нового абонемента", font=ctk.CTkFont(size=16, weight="bold"))
        lbl_title.pack(pady=(15, 10))

        ctk.CTkLabel(self, text="Клиент *:", anchor="w").pack(fill="x", padx=pad_x, pady=(5, 2))
        self.cb_client = ctk.CTkComboBox(self, width=480)
        self.cb_client.pack(padx=pad_x, pady=(0, 10))

        ctk.CTkLabel(self, text="Тарифный план *:", anchor="w").pack(fill="x", padx=pad_x, pady=(5, 2))
        self.cb_tariff = ctk.CTkComboBox(self, width=480, command=self._on_tariff_selected)
        self.cb_tariff.pack(padx=pad_x, pady=(0, 10))

        self.lbl_tariff_info = ctk.CTkLabel(
            self, text="Срок действия: - | Лимит: - | Стоимость: -",
            font=ctk.CTkFont(size=12, weight="bold"), text_color="#3b8ed0", anchor="w"
        )
        self.lbl_tariff_info.pack(fill="x", padx=pad_x, pady=(0, 10))

        ctk.CTkLabel(self, text="Дата начала действия (ГГГГ-ММ-ДД):", anchor="w").pack(fill="x", padx=pad_x, pady=(5, 2))
        self.entry_start = ctk.CTkEntry(self, width=480)
        self.entry_start.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.entry_start.pack(padx=pad_x, pady=(0, 10))

        ctk.CTkLabel(self, text="Способ оплаты *:", anchor="w").pack(fill="x", padx=pad_x, pady=(5, 2))
        self.cb_payment = ctk.CTkComboBox(self, values=["Банковская карта (card)", "Наличные (cash)", "Онлайн-оплата (online)"], width=480)
        self.cb_payment.set("Банковская карта (card)")
        self.cb_payment.pack(padx=pad_x, pady=(0, 20))

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=pad_x, pady=(10, 15))

        btn_cancel = ctk.CTkButton(btn_frame, text="Отмена", fg_color="#555555", command=self.destroy)
        btn_cancel.pack(side="right", padx=(10, 0))

        btn_confirm = ctk.CTkButton(
            btn_frame, text="Оплатить и оформить", fg_color="#28a745", hover_color="#218838",
            command=self._confirm_sale
        )
        btn_confirm.pack(side="right")

    def _load_clients(self):
        self.clients = self.db.fetch_all("SELECT id, full_name, phone FROM clients WHERE is_active = 1 ORDER BY full_name ASC")
        if self.clients:
            opts = [f"{c['full_name']} ({c['phone']})" for c in self.clients]
            self.cb_client.configure(values=opts)
            self.cb_client.set(opts[0])

    def _load_tariffs(self):
        self.tariffs = self.db.fetch_all("SELECT * FROM membership_types WHERE is_active = 1 ORDER BY price ASC")
        if self.tariffs:
            opts = [f"{t['name']} - {t['price']:.2f} BYN" for t in self.tariffs]
            self.cb_tariff.configure(values=opts)
            self.cb_tariff.set(opts[0])
            self._on_tariff_selected(opts[0])

    def _on_tariff_selected(self, selected_str):
        idx = self.cb_tariff.cget("values").index(selected_str)
        t = self.tariffs[idx]
        limit_str = "Безлимит" if t["visits_limit"] == 0 else f"{t['visits_limit']} занятий"
        self.lbl_tariff_info.configure(
            text=f"Срок: {t['duration_days']} дн. | Лимит: {limit_str} | К оплате: {t['price']:.2f} BYN"
        )

    def _confirm_sale(self):
        if not hasattr(self, "clients") or not self.clients:
            messagebox.showerror("Ошибка", "Нет активных клиентов.")
            return

        c_idx = self.cb_client.cget("values").index(self.cb_client.get())
        client = self.clients[c_idx]

        t_idx = self.cb_tariff.cget("values").index(self.cb_tariff.get())
        tariff = self.tariffs[t_idx]

        start_date = self.entry_start.get().strip()
        pay_str = self.cb_payment.get()
        if "cash" in pay_str:
            pay_type = "cash"
        elif "online" in pay_str:
            pay_type = "online"
        else:
            pay_type = "card"

        success, msg = self.db.sell_membership_transaction(
            client_id=client["id"],
            membership_type_id=tariff["id"],
            payment_type=pay_type,
            start_date=start_date
        )

        if success:
            messagebox.showinfo("Успех", msg)
            if self.on_success:
                self.on_success()
            self.destroy()
        else:
            messagebox.showerror("Ошибка оформления", msg)


class FreezeDialog(ctk.CTkToplevel):
    def __init__(self, parent, db_manager, membership_id, on_success):
        super().__init__(parent)
        self.db = db_manager
        self.membership_id = membership_id
        self.on_success = on_success

        self.title("Заморозка абонемента")
        self.geometry("380x260")
        self.resizable(False, False)
        self.transient(parent)

        pad_x = 25
        ctk.CTkLabel(self, text="Заморозка абонемента", font=ctk.CTkFont(size=15, weight="bold")).pack(pady=(15, 10))
        ctk.CTkLabel(self, text="Укажите количество дней заморозки:\n(Срок действия будет продлён на этот период)").pack(pady=(0, 10))

        self.entry_days = ctk.CTkEntry(self, width=200, placeholder_text="Количество дней (напр. 14)")
        self.entry_days.insert(0, "14")
        self.entry_days.pack(pady=(0, 20))

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=pad_x, pady=10)

        ctk.CTkButton(btn_frame, text="Отмена", width=100, fg_color="#555555", command=self.destroy).pack(side="left")
        ctk.CTkButton(btn_frame, text="Заморозить", width=120, fg_color="#17a2b8", command=self._confirm).pack(side="right")

    def _confirm(self):
        try:
            days = int(self.entry_days.get().strip())
            if days <= 0 or days > 90:
                raise ValueError("Срок заморозки должен быть от 1 до 90 дней.")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))
            return

        sql = """
            UPDATE client_memberships 
            SET status = 'frozen',
                end_date = date(end_date, '+' || ? || ' days')
            WHERE id = ? AND status = 'active'
        """
        self.db.execute_non_query(sql, (days, self.membership_id))
        messagebox.showinfo("Успех", f"Абонемент №{self.membership_id} заморожен на {days} дней.")
        if self.on_success:
            self.on_success()
        self.destroy()
