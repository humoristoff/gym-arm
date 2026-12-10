import tkinter as tk
from tkinter import ttk, messagebox
import customtkinter as ctk
import os
import sys

from database.db_manager import ROLE_LABELS, ROLE_PERMISSIONS
from gui.styles import apply_treeview_style
from gui.visits_frame import VisitsFrame
from gui.clients_frame import ClientsFrame
from gui.memberships_frame import MembershipsFrame
from gui.trainings_frame import TrainingsFrame
from gui.reports_frame import ReportsFrame


class LoginDialog(ctk.CTkToplevel):
    """Модальное окно входа и смены учётной записи сотрудника."""

    def __init__(self, parent, db_manager, initial_username="admin"):
        super().__init__(parent)
        self.db = db_manager
        self.result_user = None

        self.title("Вход в систему")
        self.geometry("400x300")
        self.resizable(False, False)
        if parent.state() != "withdrawn":
            self.transient(parent)
        self.grab_set()

        users = self.db.get_active_users()
        usernames = [u["username"] for u in users] or ["admin"]
        default_name = initial_username if initial_username in usernames else usernames[0]

        ctk.CTkLabel(
            self, text="Авторизация сотрудника", font=ctk.CTkFont(size=17, weight="bold")
        ).pack(pady=(20, 6))
        ctk.CTkLabel(
            self,
            text="Выберите учётную запись и введите пароль",
            font=ctk.CTkFont(size=12),
            text_color="#aaaaaa",
        ).pack(pady=(0, 14))

        ctk.CTkLabel(self, text="Логин (роль):", anchor="w").pack(fill="x", padx=40)
        self.cb_user = ctk.CTkComboBox(self, values=usernames, width=320)
        self.cb_user.set(default_name)
        self.cb_user.pack(pady=(4, 12))

        ctk.CTkLabel(self, text="Пароль:", anchor="w").pack(fill="x", padx=40)
        self.entry_pass = ctk.CTkEntry(self, show="*", width=320, placeholder_text="Введите пароль...")
        self.entry_pass.pack(pady=(4, 6))
        self.entry_pass.bind("<Return>", lambda _: self._submit())

        self.lbl_err = ctk.CTkLabel(self, text="", text_color="#ff6b6b", font=ctk.CTkFont(size=12))
        self.lbl_err.pack(pady=(2, 8))

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(pady=(4, 12))
        ctk.CTkButton(
            btn_row, text="Войти", width=140, fg_color="#1f6aa5",
            font=ctk.CTkFont(weight="bold"), command=self._submit
        ).pack(side="left", padx=8)
        ctk.CTkButton(
            btn_row, text="Отмена", width=110, fg_color="#444444", hover_color="#555555",
            command=self._cancel
        ).pack(side="left", padx=8)

        self.protocol("WM_DELETE_WINDOW", self._cancel)
        self.after(50, self.entry_pass.focus_set)

    def _cancel(self):
        try:
            self.grab_release()
        except Exception:
            pass
        self.destroy()

    def _submit(self):
        uname = self.cb_user.get().strip()
        pwd = self.entry_pass.get()
        user = self.db.authenticate_user(uname, pwd)
        if not user:
            self.lbl_err.configure(text="Неверный логин или пароль.")
            return
        self.result_user = user
        try:
            self.grab_release()
        except Exception:
            pass
        self.destroy()


class MainApp(ctk.CTk):
    def __init__(self, db_manager, current_user=None, require_login=False):
        super().__init__()
        self.db = db_manager
        self.login_cancelled = False

        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("blue")

        self.title("АРМ спортивного клуба — учет и управление залом")
        self.geometry("1180x720")
        self.minsize(1000, 620)

        apply_treeview_style()

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        if current_user is None:
            current_user = {
                "id": 1,
                "username": "director",
                "full_name": "Соколов Игорь Андреевич",
                "role": "director",
                "trainer_id": None,
            }
        self.current_user = current_user

        self._create_sidebar()
        self._create_content_frames()
        self.apply_user_role(self.current_user)

        if require_login:
            self.withdraw()
            self.update_idletasks()
            dlg = LoginDialog(self, self.db, initial_username="admin")
            self.wait_window(dlg)
            if dlg.result_user is None:
                self.login_cancelled = True
                self.destroy()
                return
            self.apply_user_role(dlg.result_user)
            self.deiconify()
            self.update_idletasks()
            self.lift()
            self.attributes("-topmost", True)
            self.after(150, lambda: self.attributes("-topmost", False))
            self.focus_force()

    def _create_sidebar(self):
        self.sidebar_frame = ctk.CTkFrame(self, width=240, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(8, weight=1)

        lbl_logo = ctk.CTkLabel(
            self.sidebar_frame, text="ФИТНЕС-АРМ",
            font=ctk.CTkFont(size=20, weight="bold")
        )
        lbl_logo.grid(row=0, column=0, padx=20, pady=(20, 4))

        self.lbl_role = ctk.CTkLabel(
            self.sidebar_frame, text="",
            font=ctk.CTkFont(size=12, weight="bold"), text_color="#3b8ed0"
        )
        self.lbl_role.grid(row=1, column=0, padx=16, pady=(0, 2))

        self.lbl_user_name = ctk.CTkLabel(
            self.sidebar_frame, text="",
            font=ctk.CTkFont(size=11), text_color="#b0b0b0"
        )
        self.lbl_user_name.grid(row=2, column=0, padx=16, pady=(0, 18))

        self.nav_buttons = {}

        nav_items = [
            ("visits", "Вход / Выход в зал"),
            ("clients", "Клиенты зала"),
            ("memberships", "Абонементы и тарифы"),
            ("trainings", "Тренировки и тренеры"),
            ("reports", "Отчёты и аналитика")
        ]

        for idx, (tab_id, text) in enumerate(nav_items, start=3):
            btn = ctk.CTkButton(
                self.sidebar_frame, text=text, height=38, corner_radius=8,
                font=ctk.CTkFont(size=13, weight="bold"),
                anchor="w", fg_color="transparent", text_color="#e0e0e0",
                command=lambda tid=tab_id: self.select_tab(tid)
            )
            btn.grid(row=idx, column=0, padx=15, pady=5, sticky="ew")
            self.nav_buttons[tab_id] = btn

        self.btn_switch_user = ctk.CTkButton(
            self.sidebar_frame, text="Сменить пользователя", fg_color="#2f4f6f", hover_color="#3c648c",
            height=34, font=ctk.CTkFont(size=12, weight="bold"),
            command=self._open_switch_user_dialog
        )
        self.btn_switch_user.grid(row=9, column=0, padx=15, pady=(10, 6), sticky="ew")

        self.btn_reset_db = ctk.CTkButton(
            self.sidebar_frame, text="Восстановить демо-базу", fg_color="#3a3a3a", hover_color="#4a4a4a",
            height=34, font=ctk.CTkFont(size=12),
            command=self._confirm_reset_db
        )
        self.btn_reset_db.grid(row=10, column=0, padx=15, pady=(4, 20), sticky="ew")

    def _create_content_frames(self):
        self.content_container = ctk.CTkFrame(self, fg_color="transparent")
        self.content_container.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        self.content_container.grid_columnconfigure(0, weight=1)
        self.content_container.grid_rowconfigure(0, weight=1)

        self.frames = {
            "visits": VisitsFrame(self.content_container, self.db),
            "clients": ClientsFrame(self.content_container, self.db),
            "memberships": MembershipsFrame(self.content_container, self.db),
            "trainings": TrainingsFrame(self.content_container, self.db),
            "reports": ReportsFrame(self.content_container, self.db)
        }

        for frame in self.frames.values():
            frame.grid(row=0, column=0, sticky="nsew")

    def apply_user_role(self, user: dict):
        """Применяет профиль сотрудника и разграничивает права доступа к разделам и операциям."""
        self.current_user = user
        role = user.get("role", "trainer")
        perms = ROLE_PERMISSIONS.get(role, ROLE_PERMISSIONS["trainer"])
        self.current_permissions = perms

        self.lbl_role.configure(text=ROLE_LABELS.get(role, role))
        self.lbl_user_name.configure(text=user.get("full_name", ""))

        allowed_tabs = perms.get("tabs", ("visits",))
        for tid, btn in self.nav_buttons.items():
            btn.configure(state="normal" if tid in allowed_tabs else "disabled")

        self.btn_reset_db.configure(state="normal" if perms.get("can_reset_db", False) else "disabled")

        for frame in self.frames.values():
            if hasattr(frame, "apply_role"):
                frame.apply_role(perms)

        default_tab = "trainings" if role == "trainer" else allowed_tabs[0]
        self.select_tab(default_tab)

    def _open_switch_user_dialog(self):
        dlg = LoginDialog(self, self.db, initial_username=self.current_user.get("username", "admin"))
        self.wait_window(dlg)
        if dlg.result_user is not None:
            self.apply_user_role(dlg.result_user)

    def select_tab(self, tab_id):
        allowed_tabs = getattr(self, "current_permissions", ROLE_PERMISSIONS["director"]).get("tabs", ())
        if tab_id not in allowed_tabs:
            messagebox.showwarning("Ограничение доступа", "У вашей роли недостаточно прав для открытия этого раздела.")
            return

        for tid, btn in self.nav_buttons.items():
            if tid == tab_id:
                btn.configure(fg_color="#1f6aa5", text_color="#ffffff")
            else:
                btn.configure(fg_color="transparent", text_color="#e0e0e0")

        frame = self.frames.get(tab_id)
        if frame:
            frame.tkraise()
            if hasattr(frame, "refresh_data"):
                frame.refresh_data()

    def _confirm_reset_db(self):
        if not getattr(self, "current_permissions", {}).get("can_reset_db", False):
            messagebox.showwarning("Ограничение доступа", "Восстановление базы данных доступно только руководителю клуба.")
            return
        if messagebox.askyesno("Сброс базы данных", "Восстановить базу данных к исходному демонстрационному состоянию?\n(Все пользовательские изменения будут сброшены)"):
            self.db.reset_database()
            messagebox.showinfo("Успех", "База данных успешно пересоздана с тестовыми данными.")
            for frame in self.frames.values():
                if hasattr(frame, "refresh_data"):
                    frame.refresh_data()
