import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import customtkinter as ctk
from datetime import datetime, timedelta
import os
import csv
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

class ReportsFrame(ctk.CTkFrame):
    def __init__(self, parent, db_manager):
        super().__init__(parent)
        self.db = db_manager

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self.current_report_type = "operational"
        self.current_data = []
        self.current_columns = []

        self._create_selector_bar()
        self._create_filter_bar()
        self._create_table_view()
        self.generate_report()

    def _create_selector_bar(self):
        sbar = ctk.CTkFrame(self, fg_color="transparent")
        sbar.grid(row=0, column=0, sticky="ew", padx=15, pady=(15, 10))

        self.btn_rep_op = ctk.CTkButton(
            sbar, text="1. Оперативный (Текущая загрузка)", font=ctk.CTkFont(weight="bold"),
            command=lambda: self._switch_report("operational")
        )
        self.btn_rep_op.pack(side="left", padx=(0, 10))

        self.btn_rep_sum = ctk.CTkButton(
            sbar, text="2. Сводный (Выручка за период)", fg_color="#444444", hover_color="#555555",
            command=lambda: self._switch_report("summary")
        )
        self.btn_rep_sum.pack(side="left", padx=(0, 10))

        self.btn_rep_prob = ctk.CTkButton(
            sbar, text="3. Проблемный (Контроль и риски)", fg_color="#444444", hover_color="#555555",
            command=lambda: self._switch_report("problem")
        )
        self.btn_rep_prob.pack(side="left", padx=(0, 20))

        self.btn_export_excel = ctk.CTkButton(
            sbar, text="Экспорт в Excel (.xlsx)", fg_color="#217346", hover_color="#1e6b3f",
            font=ctk.CTkFont(weight="bold"), command=self.export_excel
        )
        self.btn_export_excel.pack(side="right", padx=(10, 0))

        self.btn_export_csv = ctk.CTkButton(
            sbar, text="Экспорт в CSV", fg_color="#007acc", hover_color="#0062a3",
            command=self.export_csv
        )
        self.btn_export_csv.pack(side="right")

    def apply_role(self, perms):
        """Ограничивает доступ к сводному финансовому отчёту по роли пользователя."""
        allowed = perms.get("reports", ("operational", "summary", "problem"))
        self.btn_rep_op.configure(state="normal" if "operational" in allowed else "disabled")
        self.btn_rep_sum.configure(state="normal" if "summary" in allowed else "disabled")
        self.btn_rep_prob.configure(state="normal" if "problem" in allowed else "disabled")
        if self.current_report_type not in allowed and allowed:
            self._switch_report(allowed[0])

    def _create_filter_bar(self):
        self.fbar = ctk.CTkFrame(self, fg_color="#1e1e1e", corner_radius=8)
        self.fbar.grid(row=1, column=0, sticky="ew", padx=15, pady=(0, 10))

        self.params_container = ctk.CTkFrame(self.fbar, fg_color="transparent")
        self.params_container.pack(side="left", fill="both", expand=True, padx=10, pady=8)

        self._build_report_params()

    def _build_report_params(self):
        for widget in self.params_container.winfo_children():
            widget.destroy()

        if self.current_report_type == "operational":
            lbl_desc = ctk.CTkLabel(
                self.params_container,
                text="Оперативный отчёт: список клиентов в зале в текущий момент, занятые шкафчики и время пребывания.",
                font=ctk.CTkFont(size=12, slant="italic"), text_color="#aaaaaa"
            )
            lbl_desc.pack(side="left", padx=10)

            btn_refresh = ctk.CTkButton(self.params_container, text="Обновить данные", width=140, command=self.generate_report)
            btn_refresh.pack(side="right", padx=10)

        elif self.current_report_type == "summary":
            ctk.CTkLabel(self.params_container, text="Период с:").pack(side="left", padx=(5, 5))
            self.entry_date_from = ctk.CTkEntry(self.params_container, width=110)
            self.entry_date_from.insert(0, (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d"))
            self.entry_date_from.pack(side="left", padx=(0, 10))

            ctk.CTkLabel(self.params_container, text="по:").pack(side="left", padx=(5, 5))
            self.entry_date_to = ctk.CTkEntry(self.params_container, width=110)
            self.entry_date_to.insert(0, datetime.now().strftime("%Y-%m-%d"))
            self.entry_date_to.pack(side="left", padx=(0, 15))

            ctk.CTkLabel(self.params_container, text="Группировка:").pack(side="left", padx=(5, 5))
            self.cb_group = ctk.CTkComboBox(self.params_container, values=["По тарифам абонементов", "По способам оплаты", "По тренерам"], width=210)
            self.cb_group.set("По тарифам абонементов")
            self.cb_group.pack(side="left", padx=(0, 15))

            btn_gen = ctk.CTkButton(self.params_container, text="Сформировать", width=120, fg_color="#3b8ed0", command=self.generate_report)
            btn_gen.pack(side="left", padx=5)

        elif self.current_report_type == "problem":
            ctk.CTkLabel(self.params_container, text="Категория проблемы:").pack(side="left", padx=(5, 5))
            self.cb_problem_type = ctk.CTkComboBox(
                self.params_container,
                values=[
                    "Истекающие абонементы (срок <= 5 дней)",
                    "Исчерпан лимит визитов (остаток = 0)",
                    "Спящие клиенты (нет визитов > 30 дней)",
                    "Шкафчики на ремонте/обслуживании"
                ],
                width=340
            )
            self.cb_problem_type.set("Истекающие абонементы (срок <= 5 дней)")
            self.cb_problem_type.pack(side="left", padx=(0, 15))

            btn_gen = ctk.CTkButton(self.params_container, text="Сформировать", width=120, fg_color="#d9534f", command=self.generate_report)
            btn_gen.pack(side="left", padx=5)

    def _switch_report(self, rep_type):
        self.current_report_type = rep_type
        active_color = "#1f6aa5"
        idle_color = "#444444"

        self.btn_rep_op.configure(fg_color=active_color if rep_type == "operational" else idle_color)
        self.btn_rep_sum.configure(fg_color=active_color if rep_type == "summary" else idle_color)
        self.btn_rep_prob.configure(fg_color=active_color if rep_type == "problem" else idle_color)

        self._build_report_params()
        self.generate_report()

    def _create_table_view(self):
        self.table_frame = ctk.CTkFrame(self)
        self.table_frame.grid(row=2, column=0, sticky="nsew", padx=15, pady=(0, 10))
        self.table_frame.grid_columnconfigure(0, weight=1)
        self.table_frame.grid_rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(self.table_frame, show="headings", style="Modern.Treeview", selectmode="browse")
        self.scrollbar_y = ttk.Scrollbar(self.table_frame, orient="vertical", command=self.tree.yview)
        self.scrollbar_x = ttk.Scrollbar(self.table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=self.scrollbar_y.set, xscrollcommand=self.scrollbar_x.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        self.scrollbar_y.grid(row=0, column=1, sticky="ns")
        self.scrollbar_x.grid(row=1, column=0, sticky="ew")

        self.summary_footer = ctk.CTkLabel(
            self, text="Итоги: -", font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#1e1e1e", corner_radius=6, anchor="w", padx=15
        )
        self.summary_footer.grid(row=3, column=0, sticky="ew", padx=15, pady=(0, 15))

    def generate_report(self):
        if self.current_report_type == "operational":
            self._generate_operational()
        elif self.current_report_type == "summary":
            self._generate_summary()
        elif self.current_report_type == "problem":
            self._generate_problem()

    def _generate_operational(self):
        sql = """
            SELECT 
                v.id AS visit_id,
                c.full_name,
                c.phone,
                mt.name AS tariff_name,
                COALESCE('№' || l.locker_number || ' (' || CASE l.zone WHEN 'male' THEN 'Муж' ELSE 'Жен' END || ')', 'Без шкафчика') AS locker_str,
                v.entry_time,
                CAST((strftime('%s', 'now', 'localtime') - strftime('%s', v.entry_time)) / 60 AS INTEGER) || ' мин.' AS duration_str
            FROM visits v
            JOIN client_memberships cm ON v.client_membership_id = cm.id
            JOIN clients c ON cm.client_id = c.id
            JOIN membership_types mt ON cm.membership_type_id = mt.id
            LEFT JOIN lockers l ON v.locker_id = l.id
            WHERE v.exit_time IS NULL
            ORDER BY v.entry_time ASC
        """
        records = self.db.fetch_all(sql)

        self.current_columns = [
            ("visit_id", "№ Визита", 80),
            ("full_name", "ФИО Клиента", 240),
            ("phone", "Телефон", 140),
            ("tariff_name", "Тариф / Абонемент", 200),
            ("locker_str", "Шкафчик и зона", 150),
            ("entry_time", "Время входа", 150),
            ("duration_str", "В зале", 110)
        ]

        self._render_table(records)

        male_occ = self.db.fetch_one("SELECT COUNT(*) AS cnt FROM lockers WHERE zone = 'male' AND status = 'occupied'")["cnt"]
        fem_occ = self.db.fetch_one("SELECT COUNT(*) AS cnt FROM lockers WHERE zone = 'female' AND status = 'occupied'")["cnt"]
        self.summary_footer.configure(
            text=f"ИТОГИ ОПЕРАТИВНОГО ОТЧЁТА: В зале прямо сейчас: {len(records)} чел. | Занято мужских шкафчиков: {male_occ} | Занято женских: {fem_occ}"
        )

    def _generate_summary(self):
        d_from = self.entry_date_from.get().strip()
        d_to = self.entry_date_to.get().strip()
        grp = self.cb_group.get()

        if grp == "По тарифам абонементов":
            sql = """
                SELECT 
                    mt.name AS group_col,
                    COUNT(cm.id) AS sales_count,
                    ROUND(SUM(cm.purchase_price), 2) AS total_sum,
                    ROUND(AVG(cm.purchase_price), 2) AS avg_price,
                    MIN(cm.purchase_date) AS first_sale,
                    MAX(cm.purchase_date) AS last_sale
                FROM client_memberships cm
                JOIN membership_types mt ON cm.membership_type_id = mt.id
                WHERE cm.purchase_date BETWEEN ? AND ?
                GROUP BY mt.name
                ORDER BY total_sum DESC
            """
            records = self.db.fetch_all(sql, (d_from, d_to))
            self.current_columns = [
                ("group_col", "Наименование тарифа", 250),
                ("sales_count", "Продано (шт.)", 120),
                ("total_sum", "Выручка (BYN)", 150),
                ("avg_price", "Средний чек (BYN)", 150),
                ("first_sale", "Первая продажа", 130),
                ("last_sale", "Последняя продажа", 130)
            ]
        elif grp == "По способам оплаты":
            sql = """
                SELECT 
                    CASE payment_type 
                        WHEN 'card' THEN 'Банковская карта'
                        WHEN 'cash' THEN 'Наличные в кассу'
                        WHEN 'online' THEN 'Онлайн-оплата (ЕРИП / СБП)'
                        ELSE payment_type 
                    END AS group_col,
                    COUNT(*) AS sales_count,
                    ROUND(SUM(amount), 2) AS total_sum,
                    ROUND(AVG(amount), 2) AS avg_price,
                    ROUND(MIN(amount), 2) AS min_amount,
                    ROUND(MAX(amount), 2) AS max_amount
                FROM payments
                WHERE payment_date BETWEEN ? AND ?
                GROUP BY payment_type
                ORDER BY total_sum DESC
            """
            records = self.db.fetch_all(sql, (f"{d_from} 00:00:00", f"{d_to} 23:59:59"))
            self.current_columns = [
                ("group_col", "Способ оплаты", 220),
                ("sales_count", "Транзакций (шт.)", 140),
                ("total_sum", "Выручка (BYN)", 150),
                ("avg_price", "Средний чек (BYN)", 140),
                ("min_amount", "Мин. платёж (BYN)", 130),
                ("max_amount", "Макс. платёж (BYN)", 130)
            ]
        else:
            sql = """
                SELECT 
                    t.full_name AS group_col,
                    t.specialization,
                    COUNT(ts.id) AS sales_count,
                    ROUND(SUM(ts.price), 2) AS total_sum,
                    ROUND(AVG(ts.price), 2) AS avg_price
                FROM trainers t
                JOIN training_sessions ts ON t.id = ts.trainer_id
                WHERE ts.session_date BETWEEN ? AND ? AND ts.status = 'completed'
                GROUP BY t.id, t.full_name, t.specialization
                ORDER BY total_sum DESC
            """
            records = self.db.fetch_all(sql, (d_from, d_to))
            self.current_columns = [
                ("group_col", "ФИО Тренера", 220),
                ("specialization", "Специализация", 220),
                ("sales_count", "Проведено тренировок", 150),
                ("total_sum", "Сумма (BYN)", 140),
                ("avg_price", "Средняя стоимость (BYN)", 150)
            ]

        self._render_table(records)

        tot_sum = sum(r["total_sum"] or 0 for r in records)
        tot_ops = sum(r["sales_count"] or 0 for r in records)
        self.summary_footer.configure(
            text=f"ИТОГИ СВОДНОГО ОТЧЁТА ЗА ПЕРИОД [{d_from} - {d_to}]: Всего операций: {tot_ops} | Общая сумма выручки: {tot_sum:,.2f} BYN"
        )

    def _generate_problem(self):
        prob = self.cb_problem_type.get()

        if "срок <= 5 дней" in prob:
            cur_d = datetime.now().strftime("%Y-%m-%d")
            sql = """
                SELECT 
                    cm.id, c.full_name, c.phone, mt.name AS tariff_name,
                    cm.end_date, cm.visits_left,
                    CAST(ROUND(julianday(cm.end_date) - julianday(?)) AS INTEGER) || ' дн.' AS time_left
                FROM client_memberships cm
                JOIN clients c ON cm.client_id = c.id
                JOIN membership_types mt ON cm.membership_type_id = mt.id
                WHERE cm.status = 'active'
                  AND cm.end_date BETWEEN ? AND date(?, '+5 days')
                ORDER BY cm.end_date ASC
            """
            records = self.db.fetch_all(sql, (cur_d, cur_d, cur_d))
            self.current_columns = [
                ("id", "№ Абонемента", 100),
                ("full_name", "ФИО Клиента", 220),
                ("phone", "Телефон", 140),
                ("tariff_name", "Тарифный план", 200),
                ("end_date", "Дата окончания", 130),
                ("visits_left", "Остаток визитов", 120),
                ("time_left", "Осталось дней", 110)
            ]
            self.summary_footer.configure(
                text=f"ПРОБЛЕМНЫЙ ОТЧЁТ: Найдено {len(records)} абонементов с истекающим сроком действия (предложить продление)."
            )

        elif "остаток = 0" in prob:
            sql = """
                SELECT 
                    cm.id, c.full_name, c.phone, mt.name AS tariff_name,
                    cm.start_date || ' — ' || cm.end_date AS dates_str,
                    cm.visits_total, cm.status
                FROM client_memberships cm
                JOIN clients c ON cm.client_id = c.id
                JOIN membership_types mt ON cm.membership_type_id = mt.id
                WHERE cm.visits_total > 0 AND cm.visits_left = 0
                ORDER BY cm.end_date DESC
            """
            records = self.db.fetch_all(sql)
            self.current_columns = [
                ("id", "№ Абонемента", 100),
                ("full_name", "ФИО Клиента", 220),
                ("phone", "Телефон", 140),
                ("tariff_name", "Тарифный план", 200),
                ("dates_str", "Срок действия", 180),
                ("visits_total", "Было визитов", 110),
                ("status", "Текущий статус", 110)
            ]
            self.summary_footer.configure(
                text=f"ПРОБЛЕМНЫЙ ОТЧЁТ: Найдено {len(records)} абонементов с нулевым остатком посещений (требуется звонок / допродажа)."
            )

        elif "Спящие клиенты" in prob:
            sql = """
                SELECT 
                    c.id, c.full_name, c.phone, mt.name AS tariff_name,
                    cm.start_date || ' — ' || cm.end_date AS dates_str,
                    CASE cm.visits_total WHEN 0 THEN 'Безлимит' ELSE cm.visits_left || ' из ' || cm.visits_total END AS visits_info
                FROM client_memberships cm
                JOIN clients c ON cm.client_id = c.id
                JOIN membership_types mt ON cm.membership_type_id = mt.id
                WHERE cm.status = 'active'
                  AND NOT EXISTS (
                      SELECT 1 FROM visits v
                      WHERE v.client_membership_id = cm.id
                        AND v.entry_time >= date('now', '-30 days')
                  )
                ORDER BY c.full_name ASC
            """
            records = self.db.fetch_all(sql)
            self.current_columns = [
                ("id", "ID Клиента", 90),
                ("full_name", "ФИО Клиента", 230),
                ("phone", "Телефон", 140),
                ("tariff_name", "Активный абонемент", 210),
                ("dates_str", "Срок действия", 180),
                ("visits_info", "Остаток визитов", 130)
            ]
            self.summary_footer.configure(
                text=f"ПРОБЛЕМНЫЙ ОТЧЁТ: Найдено {len(records)} спящих клиентов (абонемент оплачен, но ни одного визита за последние 30 дней)."
            )

        else:
            sql = """
                SELECT 
                    id, locker_number,
                    CASE zone WHEN 'male' THEN 'Мужская' ELSE 'Женская' END AS zone_ru,
                    status,
                    'Требуется ремонт замка / замена ключа' AS reason
                FROM lockers
                WHERE status = 'maintenance'
            """
            records = self.db.fetch_all(sql)
            self.current_columns = [
                ("id", "ID", 70),
                ("locker_number", "Номер шкафчика", 130),
                ("zone_ru", "Раздевалка", 130),
                ("status", "Статус", 120),
                ("reason", "Причина", 280)
            ]
            self.summary_footer.configure(
                text=f"ПРОБЛЕМНЫЙ ОТЧЁТ: Шкафчиков на ремонте / обслуживании: {len(records)} шт."
            )

        self._render_table(records)

    def _render_table(self, records):
        self.current_data = records

        col_ids = [c[0] for c in self.current_columns]
        self.tree["columns"] = col_ids

        for col_id, col_name, width in self.current_columns:
            self.tree.heading(col_id, text=col_name)
            self.tree.column(col_id, width=width, anchor="w" if "name" in col_id or "full" in col_id or "tariff" in col_id else "center")

        for row in self.tree.get_children():
            self.tree.delete(row)

        if not records:
            self.tree.insert("", "end", values=["[Нет данных, соответствующих выбранным критериям]"] + [""] * (len(col_ids) - 1))
            return

        for r in records:
            vals = [r.get(c[0], "") for c in self.current_columns]
            self.tree.insert("", "end", values=vals)

    def export_excel(self):
        if not self.current_data:
            messagebox.showwarning("Внимание", "Нет данных для выгрузки в Excel.")
            return

        reports_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "reports"))
        os.makedirs(reports_dir, exist_ok=True)

        filename = f"report_{self.current_report_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"

        filepath = filedialog.asksaveasfilename(
            initialdir=reports_dir,
            initialfile=filename,
            defaultextension=".xlsx",
            filetypes=[("Excel файлы", "*.xlsx")]
        )

        if not filepath:
            return

        try:
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Отчёт АРМ"

            header_fill = PatternFill(start_color="1F497D", end_color="1F497D", fill_type="solid")
            header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")

            report_title = f"ОТЧЁТ: {self.current_report_type.upper()} | Сформирован: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}"
            ws.append([report_title])
            ws.append([])

            headers = [c[1] for c in self.current_columns]
            ws.append(headers)

            for col_idx in range(1, len(headers) + 1):
                cell = ws.cell(row=3, column=col_idx)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center")

            for r in self.current_data:
                row_vals = [r.get(c[0], "") for c in self.current_columns]
                ws.append(row_vals)

            for col in ws.columns:
                max_len = max(len(str(cell.value or '')) for cell in col)
                col_letter = openpyxl.utils.get_column_letter(col[0].column)
                ws.column_dimensions[col_letter].width = max(max_len + 3, 12)

            wb.save(filepath)
            messagebox.showinfo("Успех", f"Отчёт успешно сохранён в формате Excel:\n{filepath}")
        except Exception as e:
            messagebox.showerror("Ошибка экспорта", f"Не удалось сохранить Excel-файл:\n{e}")

    def export_csv(self):
        if not self.current_data:
            messagebox.showwarning("Внимание", "Нет данных для выгрузки в CSV.")
            return

        reports_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "reports"))
        os.makedirs(reports_dir, exist_ok=True)

        filename = f"report_{self.current_report_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        filepath = filedialog.asksaveasfilename(
            initialdir=reports_dir,
            initialfile=filename,
            defaultextension=".csv",
            filetypes=[("CSV файлы", "*.csv")]
        )

        if not filepath:
            return

        try:
            with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f, delimiter=";")
                headers = [c[1] for c in self.current_columns]
                writer.writerow(headers)
                for r in self.current_data:
                    writer.writerow([r.get(c[0], "") for c in self.current_columns])

            messagebox.showinfo("Успех", f"Отчёт успешно сохранён в формате CSV:\n{filepath}")
        except Exception as e:
            messagebox.showerror("Ошибка экспорта", f"Не удалось сохранить CSV-файл:\n{e}")
