import tkinter as tk
from datetime import datetime, timedelta
from tkinter import ttk

from account_view import profile_dialog
from ui_style import admin_style, date_picker, time_picker
from ui_style import (
    FONT, BACKGROUND, HEADER, ACCENT, TEXT, MUTED, BORDER, WINDOW, HEADER_MUTED,
    HEADER_BADGE, HEADER_BUTTON, HEADER_HOVER, SELECT, SECONDARY, BODY, PALE,
    ACCENT_HOVER, LABEL, SUCCESS, ERROR, BORDER_DARK, DANGER_PALE, DANGER_HOVER,
    SUCCESS_PALE, ERROR_PALE,
)


class AdminView:
    def __init__(self, root, on_logout, connect_db, user_id=None):
        self.root = root
        admin_style(root)
        self.root.title("GymManager | Panel administracyjny")
        self.root.geometry("1180x780")
        self.root.minsize(1020, 700)
        self.root.configure(background=WINDOW)
        header = tk.Frame(root, background=HEADER, padx=24, pady=14)
        header.pack(fill="x")
        tk.Label(header, text="G", font=(FONT, 17, "bold"), background=ACCENT, foreground="white", width=3, height=1).pack(side="left", padx=(0, 12))
        brand = tk.Frame(header, background=HEADER)
        brand.pack(side="left")
        tk.Label(brand, text="GymManager", font=(FONT, 17, "bold"), background=HEADER, foreground="white").pack(anchor="w")
        tk.Label(brand, text="SYSTEM ZARZĄDZANIA SIŁOWNIĄ", font=(FONT, 8, "bold"), background=HEADER, foreground=HEADER_MUTED).pack(anchor="w", pady=(2, 0))
        tk.Label(header, text="PANEL ADMINISTRATORA", font=(FONT, 9, "bold"), background=HEADER_BADGE, foreground=SELECT, padx=12, pady=8).pack(side="right", padx=(12, 0))
        tk.Button(header, text="Wyloguj", command=on_logout, font=(FONT, 10, "bold"), background=HEADER_BUTTON, foreground="white", activebackground=HEADER_HOVER, activeforeground="white", relief="flat", borderwidth=0, padx=14, pady=8, cursor="hand2").pack(side="right")
        if user_id is not None:
            tk.Button(header, text="Moje konto", command=lambda: profile_dialog(root, connect_db, user_id), background=HEADER_BUTTON, foreground="white", relief="flat", padx=14, pady=8).pack(side="right", padx=8)
        self.tabs = ttk.Notebook(root, style="App.TNotebook")
        self.tabs.pack(fill="both", expand=True, padx=20, pady=(14, 0))
        footer = tk.Frame(root, background=WINDOW, padx=22, pady=8)
        footer.pack(fill="x", side="bottom")
        tk.Label(footer, text="GymManager  ·  Dane zapisywane lokalnie w bazie SQLite", font=(FONT, 9), background=WINDOW, foreground=MUTED).pack(anchor="w")
        self.make_customers()
        self.make_memberships()
        self.make_trainers()
        self.make_classes()
        self.make_bookings()
        self.make_accounts()
        self.make_reports()
        self.tabs.bind("<<NotebookTabChanged>>", self.on_tab_changed)

    def make_reports(self):
        self.report_tab = tk.Frame(self.tabs, background=BACKGROUND, padx=22, pady=18)
        self.tabs.add(self.report_tab, text="Raporty")
        tk.Label(self.report_tab, text="Raporty siłowni", font=(FONT, 22, "bold"), background=BACKGROUND, foreground=TEXT).pack(anchor="w")
        tk.Label(self.report_tab, text="Podstawowe informacje o klientach i karnetach.", font=(FONT, 10), background=BACKGROUND, foreground=MUTED).pack(anchor="w", pady=(6, 24))
        cards = tk.Frame(self.report_tab, background=BACKGROUND)
        cards.pack(fill="x")
        self.report_customers = tk.StringVar(master=self.root, value="—")
        self.report_active = tk.StringVar(master=self.root, value="—")
        self.report_expired = tk.StringVar(master=self.root, value="—")
        for column, (title, value, color, detail) in enumerate((
            ("Zarejestrowani klienci", self.report_customers, ACCENT, "Wszyscy klienci w systemie"),
            ("Aktywne karnety", self.report_active, SUCCESS, "Ważne w dzisiejszym dniu"),
            ("Wygasłe karnety", self.report_expired, ERROR, "Zakończone przed dzisiaj"),
        )):
            card = tk.Frame(cards, background="white", padx=16, pady=20, highlightbackground=BORDER, highlightthickness=1)
            card.grid(row=0, column=column, sticky="nsew", padx=(0, 12) if column < 2 else 0)
            cards.columnconfigure(column, weight=1, uniform="report_cards")
            tk.Label(card, text=title, font=(FONT, 11, "bold"), background="white", foreground=LABEL).pack(anchor="w")
            tk.Label(card, textvariable=value, font=(FONT, 38, "bold"), background="white", foreground=color).pack(anchor="w", pady=12)
            tk.Label(card, text=detail, font=(FONT, 9), background="white", foreground=MUTED).pack(anchor="w")
        actions = tk.Frame(self.report_tab, background=BACKGROUND)
        actions.pack(fill="x", pady=(24, 12))
        ttk.Button(actions, text="Odśwież raport", command=self.refresh_reports).pack(side="left")
        self.report_updated = tk.StringVar(master=self.root)
        tk.Label(actions, textvariable=self.report_updated, font=(FONT, 10), background=BACKGROUND, foreground=MUTED).pack(side="left", padx=16)
        self.report_notice = tk.StringVar(master=self.root)
        tk.Label(self.report_tab, textvariable=self.report_notice, font=(FONT, 10), background=BACKGROUND, foreground=ERROR, wraplength=760, justify="left").pack(anchor="w")
        tk.Label(self.report_tab, text="Klienci są liczeni niezależnie od posiadania konta do logowania.\nKarnet jest aktywny od daty rozpoczęcia do daty wygaśnięcia włącznie.\nKarnety zaplanowane na przyszłość nie są liczone jako aktywne ani wygasłe.", font=(FONT, 10), background=BACKGROUND, foreground=MUTED, justify="left", wraplength=760).pack(anchor="w", pady=(16, 0))

    def make_accounts(self):
        tab = tk.Frame(self.tabs, background=BACKGROUND, padx=22, pady=18)
        self.tabs.add(tab, text="Konta klientów")
        tk.Label(tab, text="Konta klientów", font=(FONT, 22, "bold"), foreground=TEXT, background=BACKGROUND).pack(anchor="w")
        tk.Label(tab, text="Połącz konto logowania z danymi klienta.", font=(FONT, 10), foreground=MUTED, background=BACKGROUND).pack(anchor="w", pady=(3, 16))
        card = tk.Frame(tab, background="white", padx=18, pady=16, highlightbackground=BORDER, highlightthickness=1)
        card.pack(fill="x")
        tk.Label(card, text="Powiązanie konta", font=(FONT, 12, "bold"), foreground=TEXT, background="white").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))
        self.account_choice = tk.StringVar(master=self.root)
        self.account_customer = tk.StringVar(master=self.root)
        self.account_notice = tk.StringVar(master=self.root)
        tk.Label(card, text="Konto klienta", font=(FONT, 10), foreground=BODY, background="white").grid(row=1, column=0, sticky="w", padx=(0, 12), pady=(0, 5))
        tk.Label(card, text="Dane klienta", font=(FONT, 10), foreground=BODY, background="white").grid(row=1, column=1, sticky="w", pady=(0, 5))
        self.account_box = ttk.Combobox(card, textvariable=self.account_choice, state="readonly", style="Schedule.TCombobox")
        self.account_box.grid(row=2, column=0, sticky="ew", padx=(0, 12), pady=(0, 12))
        self.account_box.bind("<<ComboboxSelected>>", self.select_account)
        self.account_customer_box = ttk.Combobox(card, textvariable=self.account_customer, state="readonly", style="Schedule.TCombobox")
        self.account_customer_box.grid(row=2, column=1, sticky="ew", pady=(0, 12))
        card.columnconfigure(0, weight=1, uniform="account")
        card.columnconfigure(1, weight=1, uniform="account")
        actions = tk.Frame(card, background="white")
        actions.grid(row=3, column=0, columnspan=2, sticky="ew")
        tk.Button(actions, text="Zapisz powiązanie", command=self.save_account_customer, font=(FONT, 10, "bold"), background=ACCENT, foreground="white", activebackground=ACCENT_HOVER, activeforeground="white", relief="flat", borderwidth=0, padx=15, pady=8, cursor="hand2").pack(side="left")
        ttk.Button(actions, text="Odśwież konta", command=self.refresh_accounts, style="Schedule.TButton").pack(side="left", padx=8)
        ttk.Button(actions, text="Usuń wybrane konto", command=self.delete_account, style="Schedule.TButton").pack(side="right")
        tk.Label(tab, textvariable=self.account_notice, wraplength=760, font=(FONT, 10), foreground=SUCCESS, background=BACKGROUND).pack(anchor="w", pady=(12, 0))

    def make_styled_table(self, parent, columns, labels, widths):
        frame = tk.Frame(parent, background="white", highlightbackground=BORDER, highlightthickness=1)
        frame.pack(fill="both", expand=True)
        table = ttk.Treeview(frame, columns=columns, show="headings", height=2, selectmode="browse", style="Schedule.Treeview")
        for column, label, width in zip(columns, labels, widths):
            table.heading(column, text=label)
            table.column(column, width=width, minwidth=width, anchor="w" if column not in ("id", "status") else "center", stretch=column not in ("id", "status"))
        table.tag_configure("alternate", background=BACKGROUND)
        table.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=table.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        table.configure(yscrollcommand=scrollbar.set)
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        return table

    def make_customers(self):
        tab = tk.Frame(self.tabs, background=BACKGROUND, padx=22, pady=18)
        self.tabs.add(tab, text="Klienci")
        header = tk.Frame(tab, background=BACKGROUND)
        header.pack(fill="x", pady=(0, 16))
        tk.Label(header, text="Klienci siłowni", font=(FONT, 22, "bold"), foreground=TEXT, background=BACKGROUND).pack(anchor="w")
        tk.Label(header, text="Dodawaj klientów i zarządzaj ich danymi.", font=(FONT, 10), foreground=MUTED, background=BACKGROUND).pack(anchor="w", pady=(3, 0))
        card = tk.Frame(tab, background="white", padx=18, pady=14, highlightbackground=BORDER, highlightthickness=1)
        card.pack(fill="x")
        tk.Label(card, text="Dane klienta", font=(FONT, 12, "bold"), foreground=TEXT, background="white").pack(anchor="w", pady=(0, 10))
        form = tk.Frame(card, background="white")
        form.pack(fill="x")
        self.customer_name = tk.StringVar()
        self.customer_email = tk.StringVar()
        self.customer_phone = tk.StringVar()
        fields = [("Imię i nazwisko", self.customer_name), ("E-mail", self.customer_email), ("Telefon", self.customer_phone)]
        for column, (label, value) in enumerate(fields):
            tk.Label(form, text=label, font=(FONT, 10), foreground=BODY, background="white").grid(row=0, column=column, sticky="w", padx=(0, 12), pady=(0, 5))
            ttk.Entry(form, textvariable=value, style="Schedule.TEntry").grid(row=1, column=column, sticky="ew", padx=(0, 12), pady=(0, 10))
            form.columnconfigure(column, weight=1, uniform="customer")
        actions = tk.Frame(card, background="white")
        actions.pack(fill="x", pady=(2, 0))
        tk.Button(actions, text="+  Dodaj klienta", command=self.add_customer, font=(FONT, 10, "bold"), background=ACCENT, foreground="white", activebackground=ACCENT_HOVER, activeforeground="white", relief="flat", borderwidth=0, padx=15, pady=8, cursor="hand2").pack(side="left", padx=(0, 7))
        tk.Button(actions, text="Zapisz edycję", command=self.edit_customer, font=(FONT, 10), background=SECONDARY, foreground=TEXT, activebackground=BORDER_DARK, relief="flat", borderwidth=0, padx=13, pady=8, cursor="hand2").pack(side="left", padx=4)
        tk.Button(actions, text="Usuń klienta", command=self.delete_customer, font=(FONT, 10), background=DANGER_PALE, foreground=ERROR, activebackground=DANGER_HOVER, relief="flat", borderwidth=0, padx=13, pady=8, cursor="hand2").pack(side="left", padx=4)
        self.customer_notice = tk.StringVar()
        tk.Label(actions, textvariable=self.customer_notice, font=(FONT, 10), foreground=SUCCESS, background="white").pack(side="left", padx=12)
        list_header = tk.Frame(tab, background=BACKGROUND)
        list_header.pack(fill="x", pady=(18, 8))
        tk.Label(list_header, text="Lista klientów", font=(FONT, 12, "bold"), foreground=TEXT, background=BACKGROUND).pack(side="left")
        self.customer_count = tk.StringVar(value="Liczba klientów: 0")
        tk.Label(list_header, textvariable=self.customer_count, font=(FONT, 10), foreground=MUTED, background=BACKGROUND).pack(side="left", padx=12)
        ttk.Button(list_header, text="Odśwież", command=self.refresh_all, style="Schedule.TButton").pack(side="right")
        self.customer_table = self.make_styled_table(tab, ("id", "name", "email", "phone"), ("ID", "Imię i nazwisko", "E-mail", "Telefon"), (55, 230, 250, 150))
        self.customer_table.bind("<<TreeviewSelect>>", self.select_customer)
        tk.Label(tab, text="Wybierz klienta z tabeli, aby wczytać jego dane do edycji.", font=(FONT, 9), foreground=MUTED, background=BACKGROUND).pack(anchor="w", pady=(8, 0))

    def make_memberships(self):
        tab = tk.Frame(self.tabs, background=BACKGROUND, padx=22, pady=18)
        self.tabs.add(tab, text="Karnety")
        header = tk.Frame(tab, background=BACKGROUND)
        header.pack(fill="x", pady=(0, 16))
        tk.Label(header, text="Karnety klientów", font=(FONT, 22, "bold"), foreground=TEXT, background=BACKGROUND).pack(anchor="w")
        tk.Label(header, text="Przypisuj karnety i sprawdzaj ich ważność.", font=(FONT, 10), foreground=MUTED, background=BACKGROUND).pack(anchor="w", pady=(3, 0))
        card = tk.Frame(tab, background="white", padx=18, pady=14, highlightbackground=BORDER, highlightthickness=1)
        card.pack(fill="x")
        tk.Label(card, text="Nowy karnet", font=(FONT, 12, "bold"), foreground=TEXT, background="white").pack(anchor="w", pady=(0, 10))
        form = tk.Frame(card, background="white")
        form.pack(fill="x")
        self.membership_customer = tk.StringVar()
        self.membership_plan = tk.StringVar(value="1 miesiąc")
        self.membership_start = tk.StringVar()
        self.membership_end = tk.StringVar()
        fields = [("Klient", self.membership_customer), ("Rodzaj karnetu", self.membership_plan), ("Data rozpoczęcia · RRRR-MM-DD", self.membership_start), ("Data zakończenia · RRRR-MM-DD", self.membership_end)]
        for column, (label, value) in enumerate(fields):
            tk.Label(form, text=label, font=(FONT, 10), foreground=BODY, background="white").grid(row=0, column=column, sticky="w", padx=(0, 12), pady=(0, 5))
            if value is self.membership_customer:
                widget = ttk.Combobox(form, textvariable=value, state="readonly", style="Schedule.TCombobox")
                self.customer_box = widget
            elif value is self.membership_plan:
                widget = ttk.Combobox(form, textvariable=value, values=("1 miesiąc", "3 miesiące", "12 miesięcy", "Jednorazowy"), state="readonly", style="Schedule.TCombobox")
            else:
                widget = date_picker(form, value)
            widget.grid(row=1, column=column, sticky="ew", padx=(0, 12), pady=(0, 10))
            form.columnconfigure(column, weight=1, uniform="membership")
        actions = tk.Frame(card, background="white")
        actions.pack(fill="x", pady=(2, 0))
        tk.Button(actions, text="+  Dodaj karnet", command=self.add_membership, font=(FONT, 10, "bold"), background=ACCENT, foreground="white", activebackground=ACCENT_HOVER, activeforeground="white", relief="flat", borderwidth=0, padx=15, pady=8, cursor="hand2").pack(side="left")
        self.membership_notice = tk.StringVar()
        tk.Label(actions, textvariable=self.membership_notice, font=(FONT, 10), foreground=SUCCESS, background="white").pack(side="left", padx=12)
        list_header = tk.Frame(tab, background=BACKGROUND)
        list_header.pack(fill="x", pady=(18, 8))
        tk.Label(list_header, text="Lista karnetów", font=(FONT, 12, "bold"), foreground=TEXT, background=BACKGROUND).pack(side="left")
        self.membership_count = tk.StringVar(value="Liczba karnetów: 0")
        tk.Label(list_header, textvariable=self.membership_count, font=(FONT, 10), foreground=MUTED, background=BACKGROUND).pack(side="left", padx=12)
        ttk.Button(list_header, text="Odśwież", command=self.refresh_all, style="Schedule.TButton").pack(side="right")
        ttk.Button(list_header, text="Usuń karnet", style="Schedule.TButton",
                   command=lambda: self.remove_selected(self.membership_table, "karnet")).pack(side="right", padx=8)
        self.membership_table = self.make_styled_table(tab, ("id", "customer", "plan", "start", "end", "status"), ("ID", "Klient", "Rodzaj", "Od", "Do", "Status"), (45, 190, 125, 105, 105, 115))
        self.membership_table.tag_configure("Aktywny", foreground=SUCCESS, background=SUCCESS_PALE)
        self.membership_table.tag_configure("Wygasły", foreground=ERROR, background=ERROR_PALE)
        self.membership_table.tag_configure("Zaplanowany", foreground=ACCENT_HOVER, background=PALE)
        tk.Label(tab, text="Status jest ustalany automatycznie na podstawie dat karnetu.", font=(FONT, 9), foreground=MUTED, background=BACKGROUND).pack(anchor="w", pady=(8, 0))

    def make_trainers(self):
        tab = tk.Frame(self.tabs, background=BACKGROUND, padx=22, pady=12)
        self.tabs.add(tab, text="Trenerzy")
        tk.Label(tab, text="Zarządzanie trenerami", font=(FONT, 22, "bold"), foreground=TEXT, background=BACKGROUND).pack(anchor="w")
        tk.Label(tab, text="Dodaj trenera, edytuj jego dane i przypisz go do zajęć.", font=(FONT, 10), foreground=MUTED, background=BACKGROUND).pack(anchor="w", pady=(3, 8))
        card = tk.Frame(tab, background="white", padx=16, pady=8, highlightbackground=BORDER, highlightthickness=1)
        card.pack(fill="x")
        self.selected_trainer_id = None
        self.trainer_name = tk.StringVar()
        self.trainer_specialty = tk.StringVar()
        self.trainer_notice = tk.StringVar()
        self.trainer_mode = tk.StringVar(value="Nowy trener")
        tk.Label(card, textvariable=self.trainer_mode, font=(FONT, 12, "bold"), foreground=TEXT, background="white").pack(anchor="w", pady=(0, 5))
        form = tk.Frame(card, background="white")
        form.pack(fill="x")
        for column, (label, value) in enumerate((("Imię i nazwisko *", self.trainer_name), ("Specjalizacja (opcjonalnie)", self.trainer_specialty))):
            tk.Label(form, text=label, font=(FONT, 10), foreground=BODY, background="white").grid(row=0, column=column, sticky="w", pady=(0, 4))
            ttk.Entry(form, textvariable=value, style="Schedule.TEntry", width=20).grid(row=1, column=column, sticky="ew", padx=(0, 10), pady=(0, 5))
            form.columnconfigure(column, weight=1, uniform="trainer")
        actions = tk.Frame(card, background="white")
        actions.pack(fill="x")
        tk.Button(actions, text="+  Dodaj trenera", command=self.add_trainer, font=(FONT, 10, "bold"), background=ACCENT, foreground="white", activebackground=ACCENT_HOVER, activeforeground="white", relief="flat", borderwidth=0, padx=15, pady=8, cursor="hand2").pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Zapisz edycję", command=self.edit_trainer, style="Schedule.TButton").pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Wyczyść formularz", command=self.clear_trainer_form, style="Schedule.TButton").pack(side="left")
        assignment = tk.Frame(tab, background="white", padx=16, pady=8, highlightbackground=BORDER, highlightthickness=1)
        assignment.pack(fill="x", pady=(8, 0))
        tk.Label(assignment, text="Przypisz wybranego trenera do zajęć", font=(FONT, 10, "bold"), foreground=LABEL, background="white").pack(anchor="w", pady=(0, 6))
        self.trainer_class = tk.StringVar()
        self.trainer_class_box = ttk.Combobox(assignment, textvariable=self.trainer_class, state="readonly", style="Schedule.TCombobox", width=25)
        self.trainer_class_box.pack(side="left", fill="x", expand=True)
        ttk.Button(assignment, text="Przypisz trenera", command=self.assign_trainer, style="Schedule.TButton").pack(side="right", padx=(10, 0))
        tk.Label(tab, textvariable=self.trainer_notice, font=(FONT, 10), foreground=SUCCESS, background=BACKGROUND, anchor="w").pack(fill="x", pady=(6, 0))
        header = tk.Frame(tab, background=BACKGROUND)
        header.pack(fill="x", pady=(6, 8))
        self.trainer_count = tk.StringVar()
        tk.Label(header, textvariable=self.trainer_count, font=(FONT, 12, "bold"), foreground=TEXT, background=BACKGROUND).pack(side="left")
        ttk.Button(header, text="Odśwież", command=self.refresh_all, style="Schedule.TButton").pack(side="right")
        ttk.Button(header, text="Usuń trenera", style="Schedule.TButton",
                   command=lambda: self.remove_selected(self.trainer_table, "trener")).pack(side="right", padx=8)
        self.trainer_table = self.make_styled_table(tab, ("id", "name", "specialty"), ("ID", "Imię i nazwisko", "Specjalizacja"), (55, 300, 300))
        self.trainer_table.configure(height=2, selectmode="browse")
        self.trainer_table.bind("<<TreeviewSelect>>", self.select_trainer)
        tk.Label(tab, text="Wybierz trenera w tabeli, aby edytować jego dane lub przypisać go do zajęć.", font=(FONT, 9), foreground=MUTED, background=BACKGROUND).pack(anchor="w", pady=(6, 0))

    def make_classes(self):
        tab = tk.Frame(self.tabs, background=BACKGROUND, padx=22, pady=18)
        self.tabs.add(tab, text="Zajęcia")
        header = tk.Frame(tab, background=BACKGROUND)
        header.pack(fill="x", pady=(0, 16))
        tk.Label(header, text="Harmonogram zajęć", font=(FONT, 22, "bold"), foreground=TEXT, background=BACKGROUND).pack(anchor="w")
        tk.Label(header, text="Zaplanuj treningi i sprawdź nadchodzące terminy.", font=(FONT, 10), foreground=MUTED, background=BACKGROUND).pack(anchor="w", pady=(3, 0))
        card = tk.Frame(tab, background="white", padx=18, pady=14, highlightbackground=BORDER, highlightthickness=1)
        card.pack(fill="x")
        tk.Label(card, text="Nowe zajęcia", font=(FONT, 12, "bold"), foreground=TEXT, background="white").pack(anchor="w", pady=(0, 10))
        form = tk.Frame(card, background="white")
        form.pack(fill="x")
        self.class_name = tk.StringVar()
        self.class_trainer = tk.StringVar()
        now = datetime.now()
        day = now.date()
        if now.hour >= 9:
            day += timedelta(days=1)
        self.class_date = tk.StringVar(value=day.isoformat())
        self.class_time = tk.StringVar()
        self.class_capacity = tk.StringVar(value="10")
        fields = [("Nazwa zajęć", self.class_name, 0, 0, 3), ("Trener", self.class_trainer, 0, 3, 3), ("Data", self.class_date, 2, 0, 2), ("Godzina", self.class_time, 2, 2, 2), ("Limit miejsc", self.class_capacity, 2, 4, 2)]
        for label, value, row, column, span in fields:
            tk.Label(form, text=label, font=(FONT, 10), foreground=BODY, background="white").grid(row=row, column=column, columnspan=span, sticky="w", padx=(0, 12), pady=(0, 5))
            if value is self.class_trainer:
                widget = ttk.Combobox(form, textvariable=value, state="readonly", style="Schedule.TCombobox", width=18)
                self.class_trainer_box = widget
            elif value is self.class_date:
                widget = date_picker(form, value)
            elif value is self.class_time:
                widget = time_picker(form, value)
            else:
                widget = ttk.Entry(form, textvariable=value, style="Schedule.TEntry", width=12)
            widget.grid(row=row + 1, column=column, columnspan=span, sticky="ew", padx=(0, 12), pady=(0, 10))
        for column in range(6):
            form.columnconfigure(column, weight=1, uniform="schedule")
        actions = tk.Frame(card, background="white")
        actions.pack(fill="x", pady=(2, 0))
        tk.Button(actions, text="+  Dodaj zajęcia", command=self.add_class, font=(FONT, 10, "bold"), background=ACCENT, foreground="white", activebackground=ACCENT_HOVER, activeforeground="white", relief="flat", borderwidth=0, padx=18, pady=9, cursor="hand2").pack(side="left")
        self.class_notice = tk.StringVar()
        tk.Label(actions, textvariable=self.class_notice, font=(FONT, 10), foreground=SUCCESS, background="white", wraplength=440, justify="left").pack(side="left", padx=14)
        list_header = tk.Frame(tab, background=BACKGROUND)
        list_header.pack(fill="x", pady=(18, 8))
        tk.Label(list_header, text="Zaplanowane zajęcia", font=(FONT, 12, "bold"), foreground=TEXT, background=BACKGROUND).pack(side="left")
        self.class_count = tk.StringVar()
        tk.Label(list_header, textvariable=self.class_count, font=(FONT, 10), foreground=MUTED, background=BACKGROUND).pack(side="left", padx=12)
        ttk.Button(list_header, text="Odśwież", command=self.refresh_all, style="Schedule.TButton").pack(side="right")
        table_frame = tk.Frame(tab, background="white")
        table_frame.pack(fill="both", expand=True)
        columns = ("id", "name", "trainer", "date", "time", "capacity", "booked")
        ttk.Button(list_header, text="Usuń zajęcia", style="Schedule.TButton",
                   command=lambda: self.remove_selected(self.class_table, "zajęcia")).pack(side="right", padx=8)
        self.class_table = ttk.Treeview(table_frame, columns=columns, show="headings", height=2, selectmode="browse", style="Schedule.Treeview")
        for column, label, width in zip(columns, ("ID", "Zajęcia", "Trener", "Data", "Godzina", "Limit", "Zapisy"), (42, 180, 160, 110, 80, 65, 65)):
            self.class_table.heading(column, text=label)
            self.class_table.column(column, width=width, minwidth=width, stretch=column in ("name", "trainer"), anchor="w" if column in ("name", "trainer") else "center")
        self.class_table.tag_configure("alternate", background=BACKGROUND)
        self.class_table.grid(row=0, column=0, sticky="nsew")
        vertical_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.class_table.yview)
        vertical_scroll.grid(row=0, column=1, sticky="ns")
        horizontal_scroll = ttk.Scrollbar(table_frame, orient="horizontal", command=self.class_table.xview)
        horizontal_scroll.grid(row=1, column=0, sticky="ew")
        self.class_table.configure(yscrollcommand=vertical_scroll.set, xscrollcommand=horizontal_scroll.set)
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)
        self.class_empty = tk.Label(table_frame, text="Brak zaplanowanych zajęć.\nDodaj pierwsze zajęcia, korzystając z formularza powyżej.", font=(FONT, 11), foreground=MUTED, background="white", justify="center")
        tk.Label(tab, text="Terminy uporządkowane według daty i godziny  •  Wszystkie pola formularza są wymagane", font=(FONT, 9), foreground=MUTED, background=BACKGROUND).pack(anchor="w", pady=(8, 0))

    def make_bookings(self):
        tab = tk.Frame(self.tabs, background=BACKGROUND, padx=22, pady=18)
        self.booking_tab = tab
        self.tabs.add(tab, text="Zapisy")
        tk.Label(tab, text="Zapisy na zajęcia", font=(FONT, 22, "bold"), foreground=TEXT, background=BACKGROUND).pack(anchor="w")
        tk.Label(tab, text="Zarezerwuj miejsce i sprawdź uczestników wybranego treningu.", font=(FONT, 10), foreground=MUTED, background=BACKGROUND).pack(anchor="w", pady=(3, 16))
        card = tk.Frame(tab, background="white", padx=18, pady=14, highlightbackground=BORDER, highlightthickness=1)
        card.pack(fill="x")
        self.booking_customer = tk.StringVar()
        self.booking_class = tk.StringVar()
        self.booking_notice = tk.StringVar()
        for row, (label, value) in enumerate((("Klient", self.booking_customer), ("Dostępne zajęcia · wolne miejsca", self.booking_class))):
            tk.Label(card, text=label, font=(FONT, 10), foreground=BODY, background="white").grid(row=row * 2, column=0, sticky="w", pady=(0, 5))
            box = ttk.Combobox(card, textvariable=value, state="readonly", style="Schedule.TCombobox", width=30)
            box.grid(row=row * 2 + 1, column=0, sticky="ew", pady=(0, 10))
            if row == 0:
                self.booking_customer_box = box
            else:
                self.booking_class_box = box
        card.columnconfigure(0, weight=1)
        tk.Button(card, text="+  Zapisz klienta", command=self.add_booking, font=(FONT, 10, "bold"), background=ACCENT, foreground="white", activebackground=ACCENT_HOVER, activeforeground="white", relief="flat", borderwidth=0, padx=18, pady=9, cursor="hand2").grid(row=4, column=0, sticky="w")
        tk.Label(card, textvariable=self.booking_notice, font=(FONT, 10), foreground=SUCCESS, background="white", anchor="w").grid(row=5, column=0, sticky="ew", pady=(8, 0))
        filters = tk.Frame(tab, background=BACKGROUND)
        filters.pack(fill="x", pady=(16, 8))
        tk.Label(filters, text="Uczestnicy", font=(FONT, 12, "bold"), foreground=TEXT, background=BACKGROUND).pack(side="left", padx=(0, 12))
        self.participant_class = tk.StringVar(value="Wszystkie zajęcia")
        self.participant_class_box = ttk.Combobox(filters, textvariable=self.participant_class, state="readonly", style="Schedule.TCombobox", width=30)
        self.participant_class_box.pack(side="left", fill="x", expand=True)
        self.participant_class_box.bind("<<ComboboxSelected>>", self.refresh_participants)
        ttk.Button(filters, text="Odśwież", command=self.refresh_all, style="Schedule.TButton").pack(side="right", padx=(12, 0))
        ttk.Button(filters, text="Usuń zapis", style="Schedule.TButton",
                   command=lambda: self.remove_selected(self.booking_table, "zapis")).pack(side="right", padx=8)
        self.booking_table = self.make_styled_table(tab, ("id", "customer", "class", "date", "time"), ("ID zapisu", "Klient", "Zajęcia", "Data", "Godzina"), (70, 200, 190, 110, 85))
        self.participant_count = tk.StringVar()
        tk.Label(tab, textvariable=self.participant_count, font=(FONT, 9), foreground=MUTED, background=BACKGROUND).pack(anchor="w", pady=(8, 0))

    def fill_table(self, table, rows):
        for item in table.get_children():
            table.delete(item)
        for row in rows:
            table.insert("", "end", values=row)
