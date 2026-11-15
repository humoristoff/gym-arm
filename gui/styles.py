import tkinter as tk
from tkinter import ttk
import customtkinter as ctk

def apply_treeview_style():
    style = ttk.Style()
    # Использовать тему clam как основу для точной настройки цветов
    style.theme_use("clam")
    
    # Цветовая палитра под тёмную тему CustomTkinter
    bg_color = "#2b2b2b"
    fg_color = "#ffffff"
    header_bg = "#1f1f1f"
    header_fg = "#3b8ed0"
    select_bg = "#1f6aa5"
    
    style.configure(
        "Modern.Treeview",
        background=bg_color,
        foreground=fg_color,
        fieldbackground=bg_color,
        borderwidth=0,
        font=("Segoe UI", 10),
        rowheight=28
    )
    style.map(
        "Modern.Treeview",
        background=[("selected", select_bg)],
        foreground=[("selected", "#ffffff")]
    )
    
    style.configure(
        "Modern.Treeview.Heading",
        background=header_bg,
        foreground=header_fg,
        font=("Segoe UI", 10, "bold"),
        borderwidth=1,
        relief="flat"
    )
    style.map(
        "Modern.Treeview.Heading",
        background=[("active", "#333333")]
    )
