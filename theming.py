import tkinter as tk
from tkinter import ttk

def setup_style(root: tk.Tk):
    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")
    bg = "#141414"; panel = "#1e1e1e"; card = "#232323"; line = "#2c2c2c"; text = "#e5e5e5"; subtext = "#b5b5b5"
    accent = "#5e9cff"
    root.configure(bg=bg)
    style.configure("TFrame", background=panel)
    style.configure("Card.TFrame", background=card, relief="flat")
    style.configure("TLabel", background=panel, foreground=text)
    style.configure("Sub.TLabel", foreground=subtext)
    style.configure("TButton", background=line, foreground=text, borderwidth=0, padding=8)
    style.map("TButton", background=[('active', accent)], relief=[('pressed','sunken')])
    style.configure("Accent.TButton", padding=10)
    style.configure("TCheckbutton", background=panel, foreground=text)
    style.configure("TRadiobutton", background=panel, foreground=text)
    style.configure("TNotebook", background=panel, borderwidth=0)
    style.configure("TNotebook.Tab", background=line, foreground=subtext, padding=(12, 6))
    style.map("TNotebook.Tab", background=[('selected', card)], foreground=[('selected', text)])
    style.configure("Treeview", background=card, fieldbackground=card, foreground=text, bordercolor=line, rowheight=26)
    style.map("Treeview", background=[('selected', accent)])
    style.configure("Treeview.Heading", background=panel, foreground=subtext)
