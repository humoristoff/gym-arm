import tkinter as tk
from tkinter import ttk, messagebox
import customtkinter as ctk
import os
import sys

from gui.styles import apply_treeview_style
from gui.visits_frame import VisitsFrame
from gui.clients_frame import ClientsFrame
from gui.memberships_frame import MembershipsFrame
from gui.trainings_frame import TrainingsFrame
from gui.reports_frame import ReportsFrame

class MainApp(ctk.CTk):
    def __init__(self, db_manager):
        super().__init__()
        self.db = db_manager

        # Строго тёмная тема оформления
        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("blue")

        self.title("АРМ администратора тренажёрного зала")
        self.geometry("1180x720")
        self.minsize(1000, 620)

        # Применяем стили ttk.Treeview
        apply_treeview_style()

        # Разметка основного окна (Сайдбар слева + Контентная область справа)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._create_sidebar()
        self._create_content_frames()
        self.select_tab("visits")

    def _create_sidebar(self):
        self.sidebar_frame = ctk.CTkFrame(self, width=240, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(7, weight=1)

        # Заголовок системы
        lbl_logo = ctk.CTkLabel(
            self.sidebar_frame, text="ФИТНЕС-АРМ",
            font=ctk.CTkFont(size=20, weight="bold")
        )
        lbl_logo.grid(row=0, column=0, padx=20, pady=(20, 5))

        lbl_sub = ctk.CTkLabel(
            self.sidebar_frame, text="Администратор зала",
            font=ctk.CTkFont(size=12), text_color="#3b8ed0"
        )
        lbl_sub.grid(row=1, column=0, padx=20, pady=(0, 25))

        # Кнопки навигации (строгий деловой стиль)
        self.nav_buttons = {}

        nav_items = [
            ("visits", "Вход / Выход в зал"),
            ("clients", "Клиенты зала"),
            ("memberships", "Абонементы и тарифы"),
            ("trainings", "Тренировки и тренеры"),
            ("reports", "Отчёты и аналитика")
        ]

        for idx, (tab_id, text) in enumerate(nav_items, start=2):
            btn = ctk.CTkButton(
                self.sidebar_frame, text=text, height=38, corner_radius=8,
                font=ctk.CTkFont(size=13, weight="bold"),
                anchor="w", fg_color="transparent", text_color="#e0e0e0",
                command=lambda tid=tab_id: self.select_tab(tid)
            )
            btn.grid(row=idx, column=0, padx=15, pady=5, sticky="ew")
            self.nav_buttons[tab_id] = btn

        # Нижняя часть сайдбара: служебное действие
        btn_reset_db = ctk.CTkButton(
            self.sidebar_frame, text="Восстановить демо-базу", fg_color="#3a3a3a", hover_color="#4a4a4a",
            height=34, font=ctk.CTkFont(size=12),
            command=self._confirm_reset_db
        )
        btn_reset_db.grid(row=8, column=0, padx=15, pady=(10, 20), sticky="ew")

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

    def select_tab(self, tab_id):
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
        if messagebox.askyesno("Сброс базы данных", "Восстановить базу данных к исходному демонстрационному состоянию?\n(Все пользовательские изменения будут сброшены)"):
            self.db.reset_database()
            messagebox.showinfo("Успех", "База данных успешно пересоздана с тестовыми данными.")
            for frame in self.frames.values():
                if hasattr(frame, "refresh_data"):
                    frame.refresh_data()
