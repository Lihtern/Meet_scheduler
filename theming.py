from __future__ import annotations

import tkinter as tk
from tkinter import ttk


PALETTE = {
    "background": "#1c1c1c",
    "panel": "#252525",
    "surface": "#2f2f2f",
    "surface_hover": "#3a3a3a",
    "border": "#3f3f3f",
    "text": "#f5f5f5",
    "muted_text": "#c5c5c5",
    "accent": "#a0a0a0",
    "accent_text": "#121212",
    "input_bg": "#353535",
}


def setup_style(root: tk.Tk) -> dict[str, str]:
    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")

    palette = PALETTE
    root.configure(bg=palette["background"])
    root.option_add("*Font", "Segoe UI 10")
    root.tk_setPalette(
        background=palette["panel"],
        foreground=palette["text"],
        activeBackground=palette["surface_hover"],
        activeForeground=palette["text"],
        highlightColor=palette["accent"],
    )

    style.configure("TFrame", background=palette["panel"])
    style.configure(
        "Card.TFrame",
        background=palette["surface"],
        relief="flat",
        borderwidth=1,
    )
    style.configure("TLabel", background=palette["panel"], foreground=palette["text"])
    style.configure("CardTitle.TLabel", background=palette["surface"], foreground=palette["text"], font=("Segoe UI", 12, "bold"))
    style.configure("Sub.TLabel", background=palette["panel"], foreground=palette["muted_text"])

    style.configure(
        "TButton",
        background=palette["surface"],
        foreground=palette["text"],
        borderwidth=0,
        padding=(14, 8),
    )
    style.map(
        "TButton",
        background=[("active", palette["surface_hover"]), ("pressed", palette["accent"])],
        foreground=[("pressed", palette["accent_text"])],
    )
    style.configure(
        "Accent.TButton",
        background=palette["accent"],
        foreground=palette["accent_text"],
        padding=(16, 10),
    )
    style.map(
        "Accent.TButton",
        background=[("active", palette["surface_hover"]), ("pressed", palette["accent"])],
        foreground=[("active", palette["text"]), ("pressed", palette["accent_text"])],
    )

    entry_kwargs = {
        "fieldbackground": palette["input_bg"],
        "foreground": palette["text"],
        "background": palette["input_bg"],
        "bordercolor": palette["border"],
        "lightcolor": palette["border"],
        "darkcolor": palette["border"],
        "padding": 6,
    }
    style.configure("TEntry", **entry_kwargs)
    style.configure("TCombobox", **entry_kwargs)
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", palette["input_bg"])],
        selectbackground=[("readonly", palette["input_bg"])],
    )

    style.configure("TCheckbutton", background=palette["panel"], foreground=palette["text"])
    style.configure("TRadiobutton", background=palette["panel"], foreground=palette["text"])

    style.configure("TNotebook", background=palette["panel"], borderwidth=0, tabposition="n")
    style.configure(
        "TNotebook.Tab",
        background=palette["panel"],
        foreground=palette["muted_text"],
        padding=(18, 10),
    )
    style.map(
        "TNotebook.Tab",
        background=[("selected", palette["surface"])],
        foreground=[("selected", palette["text"])],
    )

    style.configure(
        "Treeview",
        background=palette["surface"],
        fieldbackground=palette["surface"],
        foreground=palette["text"],
        bordercolor=palette["border"],
        rowheight=28,
    )
    style.map("Treeview", background=[("selected", palette["accent"])], foreground=[("selected", palette["accent_text"])])
    style.configure(
        "Treeview.Heading",
        background=palette["panel"],
        foreground=palette["muted_text"],
        relief="flat",
        padding=(12, 6),
    )
    style.map("Treeview.Heading", background=[("active", palette["surface_hover"] )])

    style.configure("Horizontal.TScrollbar", troughcolor=palette["panel"], bordercolor=palette["border"])
    style.configure("Vertical.TScrollbar", troughcolor=palette["panel"], bordercolor=palette["border"])

    return palette
