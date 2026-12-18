import calendar
import tkinter as tk
from datetime import date
from tkinter import ttk

BACKGROUND = "#f1f5f9"
HEADER = "#14243b"
ACCENT = "#2563eb"
TEXT = "#172b4d"
MUTED = "#64748b"
CARD = "#ffffff"
BORDER = "#dce3ed"
FONT = "Segoe UI"
WINDOW = "#eaf0f6"
HEADER_MUTED = "#a8b9ce"
HEADER_BADGE = "#1e3a5f"
HEADER_BUTTON = "#263d5a"
HEADER_HOVER = "#365171"
SELECT = "#dbeafe"
SECONDARY = "#e2e8f0"
BODY = "#475569"
PALE = "#eff6ff"
ACCENT_HOVER = "#1d4ed8"
DARK_BLUE = "#1e40af"
TABLE_TEXT = "#243247"
TABLE_HEADER = "#f8fafc"
LABEL = "#334155"
SELECT_TEXT = "#153e75"
SUCCESS = "#15803d"
ERROR = "#b91c1c"
BORDER_DARK = "#cbd5e1"
DANGER_PALE = "#fee2e2"
DANGER_HOVER = "#fecaca"
SUCCESS_PALE = "#f0fdf4"
ERROR_PALE = "#fef2f2"
FOCUS = "#93c5fd"


def admin_style(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("App.TNotebook", background=WINDOW, borderwidth=0)
    style.configure("App.TNotebook.Tab", font=(FONT, 10, "bold"), padding=(15, 11), background=SECONDARY, foreground=BODY)
    style.map("App.TNotebook.Tab", background=[("selected", CARD), ("active", PALE)], foreground=[("selected", ACCENT_HOVER)])
    style.configure("Schedule.Treeview", font=(FONT, 10), rowheight=36, background=CARD, fieldbackground=CARD, foreground=TABLE_TEXT, borderwidth=0)
    style.configure("Schedule.Treeview.Heading", font=(FONT, 10, "bold"), padding=(9, 11), background=TABLE_HEADER, foreground=LABEL)
    style.map("Schedule.Treeview", background=[("selected", SELECT)], foreground=[("selected", SELECT_TEXT)])
    style.configure("Schedule.TEntry", padding=7, fieldbackground=CARD)
    style.configure("Schedule.TCombobox", padding=7, fieldbackground=CARD)
    style.configure("Schedule.TButton", font=(FONT, 10), padding=(13, 8))


def portal_style(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("Portal.Treeview", font=(FONT, 10), rowheight=32, background=CARD, fieldbackground=CARD, foreground=TABLE_TEXT, borderwidth=0)
    style.configure("Portal.Treeview.Heading", font=(FONT, 10, "bold"), padding=(9, 8), background=TABLE_HEADER, foreground=LABEL)
    style.map("Portal.Treeview", background=[("selected", SELECT)], foreground=[("selected", SELECT_TEXT)])
    style.configure("Portal.TButton", font=(FONT, 10, "bold"), padding=(13, 8))


def date_picker(parent, variable):
    frame = tk.Frame(parent, background=CARD)
    today = date.today()
    initial = today
    try:
        initial = date.fromisoformat(variable.get())
    except ValueError:
        pass
    year = tk.StringVar(value=str(initial.year))
    month = tk.StringVar(value=f"{initial.month:02}")
    day = tk.StringVar(value=f"{initial.day:02}")
    boxes = []
    for value, options, width in ((year, range(today.year - 5, today.year + 11), 5), (month, range(1, 13), 3), (day, range(1, 32), 3)):
        box = ttk.Combobox(frame, textvariable=value, values=[f"{n:02}" for n in options], state="readonly", width=width, style="Schedule.TCombobox")
        box.pack(side="left", fill="x", expand=True)
        boxes.append(box)

    def update(*args):
        y, m = int(year.get()), int(month.get())
        last = calendar.monthrange(y, m)[1]
        boxes[2]["values"] = [f"{n:02}" for n in range(1, last + 1)]
        if int(day.get()) > last:
            day.set(f"{last:02}")
        variable.set(f"{y:04}-{m:02}-{int(day.get()):02}")

    for value in (year, month, day):
        value.trace_add("write", update)
    update()
    return frame


def time_picker(parent, variable):
    frame = tk.Frame(parent, background=CARD)
    hour = tk.StringVar(value="09")
    minute = tk.StringVar(value="00")
    for value, options in ((hour, range(24)), (minute, range(60))):
        ttk.Combobox(frame, textvariable=value, values=[f"{n:02}" for n in options], state="readonly", width=3, style="Schedule.TCombobox").pack(side="left", fill="x", expand=True)

    def update(*args):
        variable.set(f"{hour.get()}:{minute.get()}")

    hour.trace_add("write", update)
    minute.trace_add("write", update)
    update()
    return frame
