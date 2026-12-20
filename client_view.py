import tkinter as tk
from tkinter import ttk

from account_view import profile_dialog
from ui_style import portal_style
from ui_style import (
    FONT, BACKGROUND, HEADER, ACCENT, TEXT, MUTED, BORDER, WINDOW, HEADER_MUTED,
    HEADER_BADGE, HEADER_BUTTON, HEADER_HOVER, BODY,
)


class ClientView:
    def __init__(self, root, user_id, connect_db, on_logout):
        self.root = root
        self.user_id = user_id
        self.connect_db = connect_db
        root.title("GymManager - panel klienta")
        root.geometry("1080x820")
        root.minsize(900, 700)
        root.configure(background=WINDOW)
        toolbar = tk.Frame(root, background=HEADER, padx=24, pady=14)
        toolbar.pack(fill="x")
        tk.Label(toolbar, text="G", font=(FONT, 17, "bold"), background=ACCENT, foreground="white", width=3, height=1).pack(side="left", padx=(0, 12))
        brand = tk.Frame(toolbar, background=HEADER)
        brand.pack(side="left")
        tk.Label(brand, text="GymManager", font=(FONT, 16, "bold"), background=HEADER, foreground="white").pack(anchor="w")
        tk.Label(brand, text="PANEL KLIENTA", font=(FONT, 8, "bold"), background=HEADER, foreground=HEADER_MUTED).pack(anchor="w", pady=(2, 0))
        tk.Button(toolbar, text="Wyloguj", command=on_logout, font=(FONT, 10, "bold"), background=HEADER_BUTTON, foreground="white", activebackground=HEADER_HOVER, activeforeground="white", relief="flat", borderwidth=0, padx=14, pady=8, cursor="hand2").pack(side="right")
        tk.Button(toolbar, text="Odśwież", command=self.refresh, font=(FONT, 10), background=HEADER_BADGE, foreground="white", activebackground=HEADER_HOVER, activeforeground="white", relief="flat", borderwidth=0, padx=14, pady=8, cursor="hand2").pack(side="right", padx=10)
        tk.Button(toolbar, text="Moje konto", command=lambda: profile_dialog(root, connect_db, user_id), background=HEADER_BUTTON, foreground="white", relief="flat", padx=14, pady=8).pack(side="right", padx=8)
        portal_style(root)
        page = tk.Frame(root, background=BACKGROUND, padx=22, pady=16)
        page.pack(fill="both", expand=True)
        self.greeting = tk.StringVar(master=root)
        self.notice = tk.StringVar(master=root)
        self.membership_notice = tk.StringVar(master=root)
        self.booking_notice = tk.StringVar(master=root)
        tk.Label(page, textvariable=self.greeting, font=(FONT, 22, "bold"), background=BACKGROUND, foreground=TEXT).pack(anchor="w")
        tk.Label(page, textvariable=self.notice, font=(FONT, 10), background=BACKGROUND, foreground=BODY, wraplength=900, justify="left").pack(anchor="w", pady=(5, 12))
        tabs = ttk.Notebook(page)
        tabs.pack(fill="both", expand=True)
        mine = tk.Frame(tabs, background=BACKGROUND, pady=8)
        schedule = tk.Frame(tabs, background=BACKGROUND, pady=8)
        tabs.add(mine, text="Moje karnety i zapisy")
        tabs.add(schedule, text="Dostępne zajęcia")
        self.available_notice = tk.StringVar(master=root)
        tk.Label(schedule, textvariable=self.available_notice, background=BACKGROUND,
                 foreground=BODY, font=(FONT, 10)).pack(anchor="w", pady=(0, 6))
        tabs.bind("<<NotebookTabChanged>>", lambda event: self.refresh())
        self.membership_table = self.make_table(mine, "Moje karnety", ("plan", "start", "end", "status"), ("Rodzaj", "Ważny od", "Data wygaśnięcia", "Status"))
        tk.Label(mine, textvariable=self.membership_notice, background=BACKGROUND, foreground=MUTED, font=(FONT, 9)).pack(anchor="w", pady=(2, 10))
        self.booking_table = self.make_table(mine, "Moje zapisy na zajęcia", ("booking_id", "name", "trainer", "date", "time"), ("ID", "Zajęcia", "Trener", "Data", "Godzina"))
        self.booking_table.column("booking_id", width=0, minwidth=0, stretch=False)
        self.booking_table.configure(displaycolumns=("name", "trainer", "date", "time"))
        actions = tk.Frame(mine, background=BACKGROUND)
        actions.pack(fill="x", pady=(6, 12))
        ttk.Button(actions, text="Anuluj wybrany zapis", command=self.cancel_booking, style="Portal.TButton").pack(side="left")
        self.booking_notice_label = tk.Label(page, textvariable=self.booking_notice, background=BACKGROUND, foreground=MUTED, font=(FONT, 9))
        self.booking_notice_label.pack(before=tabs, anchor="w", pady=(0, 6))
        self.available_table = self.make_table(schedule, "Dostępne zajęcia", ("class_id", "name", "trainer", "date", "time", "places"), ("ID", "Zajęcia", "Trener", "Data", "Godzina", "Wolne miejsca"))
        self.available_table.column("class_id", width=0, minwidth=0, stretch=False)
        self.available_table.configure(displaycolumns=("name", "trainer", "date", "time", "places"))
        self.book_button = ttk.Button(schedule, text="Zapisz się na wybrane zajęcia",
                                      command=self.book_class, style="Portal.TButton")
        self.book_button.pack(anchor="w", pady=(6, 0))


    def make_table(self, parent, title, columns, labels):
        card = tk.Frame(parent, background="white", padx=14, pady=10, highlightbackground=BORDER, highlightthickness=1)
        card.pack(fill="both", expand=True, pady=(0, 8))
        tk.Label(card, text=title, font=(FONT, 12, "bold"), background="white", foreground=TEXT).pack(anchor="w", pady=(0, 7))
        frame = ttk.Frame(card)
        frame.pack(fill="both", expand=True)
        table = ttk.Treeview(frame, columns=columns, show="headings", height=1, selectmode="browse", style="Portal.Treeview")
        for column, label in zip(columns, labels):
            table.heading(column, text=label)
            table.column(column, width=150, minwidth=80)
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=table.yview)
        scrollbar.pack(side="right", fill="y")
        table.configure(yscrollcommand=scrollbar.set)
        table.pack(fill="both", expand=True)
        return table
