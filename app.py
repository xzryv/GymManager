import hashlib
import hmac
import secrets
import sqlite3
import tkinter as tk
from pathlib import Path
from tkinter import ttk, messagebox
from datetime import date, time, datetime
from customer_memberships import get_customers, add_customer, edit_customer, delete_customer, get_memberships, add_membership
from client_portal import ClientPortal

DB = Path(__file__).with_name("gymmanager.db")


def connect_db():
    db = sqlite3.connect(DB)
    db.execute("PRAGMA foreign_keys = ON")
    return db


def create_tables():
    db = connect_db()
    db.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        login TEXT NOT NULL UNIQUE,
        password_salt BLOB NOT NULL,
        password_hash BLOB NOT NULL,
        role TEXT NOT NULL DEFAULT 'client',
        customer_id INTEGER REFERENCES customers(id) ON DELETE SET NULL
    );
    CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        phone TEXT
    );
    CREATE TABLE IF NOT EXISTS trainers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        specialty TEXT
    );
    CREATE TABLE IF NOT EXISTS memberships (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER NOT NULL,
        plan TEXT NOT NULL,
        start_date TEXT NOT NULL,
        end_date TEXT NOT NULL,
        FOREIGN KEY(customer_id) REFERENCES customers(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS classes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        trainer_id INTEGER,
        class_date TEXT NOT NULL,
        class_time TEXT NOT NULL,
        capacity INTEGER NOT NULL,
        FOREIGN KEY(trainer_id) REFERENCES trainers(id) ON DELETE SET NULL
    );
    CREATE TABLE IF NOT EXISTS bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER NOT NULL,
        class_id INTEGER NOT NULL,
        UNIQUE(customer_id, class_id),
        FOREIGN KEY(customer_id) REFERENCES customers(id) ON DELETE CASCADE,
        FOREIGN KEY(class_id) REFERENCES classes(id) ON DELETE CASCADE
    );
    """)
    columns = {row[1] for row in db.execute("PRAGMA table_info(users)")}
    if "role" not in columns:
        db.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'client'")
        db.execute("UPDATE users SET role = 'admin' WHERE id = (SELECT MIN(id) FROM users)")
    if "customer_id" not in columns:
        db.execute("ALTER TABLE users ADD COLUMN customer_id INTEGER REFERENCES customers(id) ON DELETE SET NULL")
    db.commit()
    db.close()


def reserve_class(customer_id, class_id):
    db = connect_db()
    try:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT id FROM customers WHERE id = ?", (customer_id,)).fetchone() is None:
            raise ValueError("Wybrany klient nie istnieje. Odśwież listę klientów.")
        row = db.execute("SELECT class_date, class_time, capacity FROM classes WHERE id = ?", (class_id,)).fetchone()
        if row is None:
            raise ValueError("Wybrane zajęcia nie istnieją. Odśwież harmonogram.")
        if f"{row[0]} {row[1]}" <= datetime.now().strftime("%Y-%m-%d %H:%M"):
            raise ValueError("Nie można zapisać klienta na zajęcia, które już się rozpoczęły.")
        if db.execute("SELECT id FROM bookings WHERE customer_id = ? AND class_id = ?", (customer_id, class_id)).fetchone():
            raise ValueError("Ten klient jest już zapisany na wybrane zajęcia.")
        count = db.execute("SELECT COUNT(*) FROM bookings WHERE class_id = ?", (class_id,)).fetchone()[0]
        if count >= row[2]:
            raise ValueError("Brak wolnych miejsc na wybrane zajęcia.")
        db.execute("INSERT INTO bookings (customer_id, class_id) VALUES (?, ?)", (customer_id, class_id))
        db.commit()
    finally:
        db.close()


def has_users():
    db = connect_db()
    try:
        return db.execute("SELECT 1 FROM users LIMIT 1").fetchone() is not None
    finally:
        db.close()


def create_first_account(login, password):
    create_account(login, password, first_only=True)


def create_account(login, password, first_only=False):
    login = login.strip()
    if not login or not password.strip():
        raise ValueError("Podaj login i hasło.")
    salt = secrets.token_bytes(16)
    password_hash = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 600000)
    db = connect_db()
    try:
        db.execute("BEGIN IMMEDIATE")
        if first_only and db.execute("SELECT 1 FROM users LIMIT 1").fetchone():
            raise ValueError("Pierwsze konto już istnieje. Zaloguj się.")
        role = "client" if db.execute("SELECT 1 FROM users LIMIT 1").fetchone() else "admin"
        db.execute("INSERT INTO users (login, password_salt, password_hash, role) VALUES (?, ?, ?, ?)", (login, salt, password_hash, role))
        db.commit()
    except sqlite3.IntegrityError:
        raise ValueError("Ten login jest już zajęty. Wybierz inny.") from None
    finally:
        db.close()


def authenticate(login, password):
    if not login.strip() or not password.strip():
        return False
    db = connect_db()
    try:
        user = db.execute("SELECT password_salt, password_hash FROM users WHERE login = ?", (login.strip(),)).fetchone()
    finally:
        db.close()
    if user is None:
        return False
    password_hash = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), user[0], 600000)
    return hmac.compare_digest(password_hash, user[1])


def get_report_data():
    db = connect_db()
    try:
        return db.execute("""
            SELECT
                (SELECT COUNT(*) FROM customers),
                (SELECT COUNT(*) FROM memberships WHERE start_date <= date('now') AND end_date >= date('now')),
                (SELECT COUNT(*) FROM memberships WHERE end_date < date('now') AND start_date <= date('now')),
                datetime('now', 'localtime')
        """).fetchone()
    finally:
        db.close()


class GymManager:
    def __init__(self, root, on_logout):
        self.root = root
        self.setup_style()
        self.root.title("GymManager | Panel administracyjny")
        self.root.geometry("1180x780")
        self.root.minsize(1020, 700)
        self.root.configure(background="#eaf0f6")
        header = tk.Frame(root, background="#14243b", padx=24, pady=14)
        header.pack(fill="x")
        tk.Label(header, text="G", font=("Segoe UI", 17, "bold"), background="#2563eb", foreground="white", width=3, height=1).pack(side="left", padx=(0, 12))
        brand = tk.Frame(header, background="#14243b")
        brand.pack(side="left")
        tk.Label(brand, text="GymManager", font=("Segoe UI", 17, "bold"), background="#14243b", foreground="white").pack(anchor="w")
        tk.Label(brand, text="SYSTEM ZARZĄDZANIA SIŁOWNIĄ", font=("Segoe UI", 8, "bold"), background="#14243b", foreground="#a8b9ce").pack(anchor="w", pady=(2, 0))
        tk.Label(header, text="PANEL ADMINISTRATORA", font=("Segoe UI", 9, "bold"), background="#1e3a5f", foreground="#dbeafe", padx=12, pady=8).pack(side="right", padx=(12, 0))
        tk.Button(header, text="Wyloguj", command=on_logout, font=("Segoe UI", 10, "bold"), background="#263d5a", foreground="white", activebackground="#365171", activeforeground="white", relief="flat", borderwidth=0, padx=14, pady=8, cursor="hand2").pack(side="right")
        self.tabs = ttk.Notebook(root, style="App.TNotebook")
        self.tabs.pack(fill="both", expand=True, padx=20, pady=(14, 0))
        footer = tk.Frame(root, background="#eaf0f6", padx=22, pady=8)
        footer.pack(fill="x", side="bottom")
        tk.Label(footer, text="GymManager  ·  Dane zapisywane lokalnie w bazie SQLite", font=("Segoe UI", 9), background="#eaf0f6", foreground="#64748b").pack(anchor="w")
        self.make_customers()
        self.make_memberships()
        self.make_trainers()
        self.make_classes()
        self.make_bookings()
        self.make_accounts()
        self.make_reports()
        self.tabs.bind("<<NotebookTabChanged>>", self.on_tab_changed)
        self.refresh_all()

    def setup_style(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("App.TNotebook", background="#eaf0f6", borderwidth=0, tabmargins=(0, 0, 0, 0))
        style.configure("App.TNotebook.Tab", font=("Segoe UI", 10, "bold"), padding=(15, 11), background="#e2e8f0", foreground="#475569", borderwidth=0)
        style.map("App.TNotebook.Tab", background=[("selected", "#ffffff"), ("active", "#eff6ff")], foreground=[("selected", "#1d4ed8"), ("active", "#1e40af")])
        style.configure("Schedule.Treeview", font=("Segoe UI", 10), rowheight=36, background="#ffffff", fieldbackground="#ffffff", foreground="#243247", borderwidth=0)
        style.configure("Schedule.Treeview.Heading", font=("Segoe UI", 10, "bold"), padding=(9, 11), background="#f8fafc", foreground="#334155", relief="flat")
        style.map("Schedule.Treeview", background=[("selected", "#dbeafe")], foreground=[("selected", "#153e75")])
        style.configure("Schedule.TEntry", padding=7, fieldbackground="#ffffff")
        style.configure("Schedule.TCombobox", padding=7, fieldbackground="#ffffff")
        style.configure("Schedule.TButton", font=("Segoe UI", 10), padding=(13, 8))
        style.configure("App.TButton", font=("Segoe UI", 10, "bold"), padding=(14, 9))
    def make_reports(self):
        self.report_tab = tk.Frame(self.tabs, background="#f1f5f9", padx=22, pady=18)
        self.tabs.add(self.report_tab, text="Raporty")
        tk.Label(self.report_tab, text="Raporty siłowni", font=("Segoe UI", 22, "bold"), background="#f1f5f9", foreground="#172b4d").pack(anchor="w")
        tk.Label(self.report_tab, text="Podstawowe informacje o klientach i karnetach.", font=("Segoe UI", 10), background="#f1f5f9", foreground="#64748b").pack(anchor="w", pady=(6, 24))
        cards = tk.Frame(self.report_tab, background="#f1f5f9")
        cards.pack(fill="x")
        self.report_customers = tk.StringVar(master=self.root, value="—")
        self.report_active = tk.StringVar(master=self.root, value="—")
        self.report_expired = tk.StringVar(master=self.root, value="—")
        for column, (title, value, color, detail) in enumerate((
            ("Zarejestrowani klienci", self.report_customers, "#2563eb", "Wszyscy klienci w systemie"),
            ("Aktywne karnety", self.report_active, "#15803d", "Ważne w dzisiejszym dniu"),
            ("Wygasłe karnety", self.report_expired, "#b91c1c", "Zakończone przed dzisiaj"),
        )):
            card = tk.Frame(cards, background="white", padx=16, pady=20, highlightbackground="#dce3ed", highlightthickness=1)
            card.grid(row=0, column=column, sticky="nsew", padx=(0, 12) if column < 2 else 0)
            cards.columnconfigure(column, weight=1, uniform="report_cards")
            tk.Label(card, text=title, font=("Segoe UI", 11, "bold"), background="white", foreground="#334155").pack(anchor="w")
            tk.Label(card, textvariable=value, font=("Segoe UI", 38, "bold"), background="white", foreground=color).pack(anchor="w", pady=12)
            tk.Label(card, text=detail, font=("Segoe UI", 9), background="white", foreground="#64748b").pack(anchor="w")
        actions = tk.Frame(self.report_tab, background="#f1f5f9")
        actions.pack(fill="x", pady=(24, 12))
        ttk.Button(actions, text="Odśwież raport", command=self.refresh_reports).pack(side="left")
        self.report_updated = tk.StringVar(master=self.root)
        tk.Label(actions, textvariable=self.report_updated, font=("Segoe UI", 10), background="#f1f5f9", foreground="#64748b").pack(side="left", padx=16)
        self.report_notice = tk.StringVar(master=self.root)
        tk.Label(self.report_tab, textvariable=self.report_notice, font=("Segoe UI", 10), background="#f1f5f9", foreground="#b91c1c", wraplength=760, justify="left").pack(anchor="w")
        tk.Label(self.report_tab, text="Klienci są liczeni niezależnie od posiadania konta do logowania.\nKarnet jest aktywny od daty rozpoczęcia do daty wygaśnięcia włącznie.\nKarnety zaplanowane na przyszłość nie są liczone jako aktywne ani wygasłe.", font=("Segoe UI", 10), background="#f1f5f9", foreground="#64748b", justify="left", wraplength=760).pack(anchor="w", pady=(16, 0))

    def on_tab_changed(self, event):
        if self.tabs.select() == str(self.report_tab):
            self.refresh_reports()

    def refresh_reports(self):
        try:
            customers, active, expired, updated = get_report_data()
        except sqlite3.Error:
            for value in (self.report_customers, self.report_active, self.report_expired):
                value.set("—")
            self.report_updated.set("")
            self.report_notice.set("Nie udało się odczytać raportu. Sprawdź dostęp do bazy i wybierz Odśwież raport.")
            return
        self.report_customers.set(str(customers))
        self.report_active.set(str(active))
        self.report_expired.set(str(expired))
        self.report_updated.set(f"Ostatnia aktualizacja: {updated}")
        self.report_notice.set("")

    def make_accounts(self):
        tab = tk.Frame(self.tabs, background="#f1f5f9", padx=22, pady=18)
        self.tabs.add(tab, text="Konta klientów")
        tk.Label(tab, text="Konta klientów", font=("Segoe UI", 22, "bold"), foreground="#172b4d", background="#f1f5f9").pack(anchor="w")
        tk.Label(tab, text="Połącz konto logowania z danymi klienta.", font=("Segoe UI", 10), foreground="#64748b", background="#f1f5f9").pack(anchor="w", pady=(3, 16))
        card = tk.Frame(tab, background="white", padx=18, pady=16, highlightbackground="#dce3ed", highlightthickness=1)
        card.pack(fill="x")
        tk.Label(card, text="Powiązanie konta", font=("Segoe UI", 12, "bold"), foreground="#172b4d", background="white").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))
        self.account_choice = tk.StringVar(master=self.root)
        self.account_customer = tk.StringVar(master=self.root)
        self.account_notice = tk.StringVar(master=self.root)
        tk.Label(card, text="Konto klienta", font=("Segoe UI", 10), foreground="#475569", background="white").grid(row=1, column=0, sticky="w", padx=(0, 12), pady=(0, 5))
        tk.Label(card, text="Dane klienta", font=("Segoe UI", 10), foreground="#475569", background="white").grid(row=1, column=1, sticky="w", pady=(0, 5))
        self.account_box = ttk.Combobox(card, textvariable=self.account_choice, state="readonly", style="Schedule.TCombobox")
        self.account_box.grid(row=2, column=0, sticky="ew", padx=(0, 12), pady=(0, 12))
        self.account_box.bind("<<ComboboxSelected>>", self.select_account)
        self.account_customer_box = ttk.Combobox(card, textvariable=self.account_customer, state="readonly", style="Schedule.TCombobox")
        self.account_customer_box.grid(row=2, column=1, sticky="ew", pady=(0, 12))
        card.columnconfigure(0, weight=1, uniform="account")
        card.columnconfigure(1, weight=1, uniform="account")
        actions = tk.Frame(card, background="white")
        actions.grid(row=3, column=0, columnspan=2, sticky="ew")
        tk.Button(actions, text="Zapisz powiązanie", command=self.save_account_customer, font=("Segoe UI", 10, "bold"), background="#2563eb", foreground="white", activebackground="#1d4ed8", activeforeground="white", relief="flat", borderwidth=0, padx=15, pady=8, cursor="hand2").pack(side="left")
        ttk.Button(actions, text="Odśwież konta", command=self.refresh_accounts, style="Schedule.TButton").pack(side="left", padx=8)
        tk.Label(tab, textvariable=self.account_notice, wraplength=760, font=("Segoe UI", 10), foreground="#15803d", background="#f1f5f9").pack(anchor="w", pady=(12, 0))
    def refresh_accounts(self):
        db = connect_db()
        try:
            accounts = db.execute("SELECT id, login, customer_id FROM users WHERE role = 'client' ORDER BY login").fetchall()
            customers = db.execute("SELECT id, name FROM customers ORDER BY name").fetchall()
        finally:
            db.close()
        self.accounts = {f"{row[0]} - {row[1]}": (row[0], row[2]) for row in accounts}
        self.account_customers = {"Brak powiązania": None}
        self.account_customers.update({f"{row[0]} - {row[1]}": row[0] for row in customers})
        self.account_box["values"] = list(self.accounts)
        self.account_customer_box["values"] = list(self.account_customers)
        if self.account_choice.get() not in self.accounts:
            self.account_choice.set("")
        self.select_account()

    def select_account(self, event=None):
        account = self.accounts.get(self.account_choice.get())
        customer_id = account[1] if account else None
        self.account_customer.set(next((label for label, value in self.account_customers.items() if value == customer_id), "Brak powiązania"))

    def save_account_customer(self):
        account = self.accounts.get(self.account_choice.get())
        if account is None or self.account_customer.get() not in self.account_customers:
            self.account_notice.set("Wybierz konto i klienta.")
            return
        db = connect_db()
        try:
            db.execute("UPDATE users SET customer_id = ? WHERE id = ? AND role = 'client'", (self.account_customers[self.account_customer.get()], account[0]))
            db.commit()
        except sqlite3.Error:
            self.account_notice.set("Nie udało się zapisać powiązania. Odśwież listy i spróbuj ponownie.")
            return
        finally:
            db.close()
        self.refresh_accounts()
        self.account_notice.set("Powiązanie zostało zapisane.")

    def make_table(self, tab, columns, labels):
        table = ttk.Treeview(tab, columns=columns, show="headings", height=13)
        for column, label in zip(columns, labels):
            table.heading(column, text=label)
            table.column(column, width=125)
        table.pack(fill="both", expand=True, pady=10)
        return table

    def make_styled_table(self, parent, columns, labels, widths):
        frame = tk.Frame(parent, background="white", highlightbackground="#dce3ed", highlightthickness=1)
        frame.pack(fill="both", expand=True)
        table = ttk.Treeview(frame, columns=columns, show="headings", height=7, style="Schedule.Treeview")
        for column, label, width in zip(columns, labels, widths):
            table.heading(column, text=label)
            table.column(column, width=width, minwidth=width, anchor="w" if column not in ("id", "status") else "center", stretch=column not in ("id", "status"))
        table.tag_configure("alternate", background="#f1f5f9")
        table.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=table.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        table.configure(yscrollcommand=scrollbar.set)
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        return table

    def make_customers(self):
        tab = tk.Frame(self.tabs, background="#f1f5f9", padx=22, pady=18)
        self.tabs.add(tab, text="Klienci")
        header = tk.Frame(tab, background="#f1f5f9")
        header.pack(fill="x", pady=(0, 16))
        tk.Label(header, text="Klienci siłowni", font=("Segoe UI", 22, "bold"), foreground="#172b4d", background="#f1f5f9").pack(anchor="w")
        tk.Label(header, text="Dodawaj klientów i zarządzaj ich danymi.", font=("Segoe UI", 10), foreground="#64748b", background="#f1f5f9").pack(anchor="w", pady=(3, 0))
        card = tk.Frame(tab, background="white", padx=18, pady=14, highlightbackground="#dce3ed", highlightthickness=1)
        card.pack(fill="x")
        tk.Label(card, text="Dane klienta", font=("Segoe UI", 12, "bold"), foreground="#172b4d", background="white").pack(anchor="w", pady=(0, 10))
        form = tk.Frame(card, background="white")
        form.pack(fill="x")
        self.customer_name = tk.StringVar()
        self.customer_email = tk.StringVar()
        self.customer_phone = tk.StringVar()
        fields = [("Imię i nazwisko", self.customer_name), ("E-mail", self.customer_email), ("Telefon", self.customer_phone)]
        for column, (label, value) in enumerate(fields):
            tk.Label(form, text=label, font=("Segoe UI", 10), foreground="#475569", background="white").grid(row=0, column=column, sticky="w", padx=(0, 12), pady=(0, 5))
            ttk.Entry(form, textvariable=value, style="Schedule.TEntry").grid(row=1, column=column, sticky="ew", padx=(0, 12), pady=(0, 10))
            form.columnconfigure(column, weight=1, uniform="customer")
        actions = tk.Frame(card, background="white")
        actions.pack(fill="x", pady=(2, 0))
        tk.Button(actions, text="+  Dodaj klienta", command=self.add_customer, font=("Segoe UI", 10, "bold"), background="#2563eb", foreground="white", activebackground="#1d4ed8", activeforeground="white", relief="flat", borderwidth=0, padx=15, pady=8, cursor="hand2").pack(side="left", padx=(0, 7))
        tk.Button(actions, text="Zapisz edycję", command=self.edit_customer, font=("Segoe UI", 10), background="#e2e8f0", foreground="#172b4d", activebackground="#cbd5e1", relief="flat", borderwidth=0, padx=13, pady=8, cursor="hand2").pack(side="left", padx=4)
        tk.Button(actions, text="Usuń klienta", command=self.delete_customer, font=("Segoe UI", 10), background="#fee2e2", foreground="#b91c1c", activebackground="#fecaca", relief="flat", borderwidth=0, padx=13, pady=8, cursor="hand2").pack(side="left", padx=4)
        self.customer_notice = tk.StringVar()
        tk.Label(actions, textvariable=self.customer_notice, font=("Segoe UI", 10), foreground="#15803d", background="white").pack(side="left", padx=12)
        list_header = tk.Frame(tab, background="#f1f5f9")
        list_header.pack(fill="x", pady=(18, 8))
        tk.Label(list_header, text="Lista klientów", font=("Segoe UI", 12, "bold"), foreground="#172b4d", background="#f1f5f9").pack(side="left")
        self.customer_count = tk.StringVar(value="Liczba klientów: 0")
        tk.Label(list_header, textvariable=self.customer_count, font=("Segoe UI", 10), foreground="#64748b", background="#f1f5f9").pack(side="left", padx=12)
        ttk.Button(list_header, text="Odśwież", command=self.refresh_all, style="Schedule.TButton").pack(side="right")
        self.customer_table = self.make_styled_table(tab, ("id", "name", "email", "phone"), ("ID", "Imię i nazwisko", "E-mail", "Telefon"), (55, 230, 250, 150))
        self.customer_table.bind("<<TreeviewSelect>>", self.select_customer)
        tk.Label(tab, text="Wybierz klienta z tabeli, aby wczytać jego dane do edycji.", font=("Segoe UI", 9), foreground="#64748b", background="#f1f5f9").pack(anchor="w", pady=(8, 0))


    def make_memberships(self):
        tab = tk.Frame(self.tabs, background="#f1f5f9", padx=22, pady=18)
        self.tabs.add(tab, text="Karnety")
        header = tk.Frame(tab, background="#f1f5f9")
        header.pack(fill="x", pady=(0, 16))
        tk.Label(header, text="Karnety klientów", font=("Segoe UI", 22, "bold"), foreground="#172b4d", background="#f1f5f9").pack(anchor="w")
        tk.Label(header, text="Przypisuj karnety i sprawdzaj ich ważność.", font=("Segoe UI", 10), foreground="#64748b", background="#f1f5f9").pack(anchor="w", pady=(3, 0))
        card = tk.Frame(tab, background="white", padx=18, pady=14, highlightbackground="#dce3ed", highlightthickness=1)
        card.pack(fill="x")
        tk.Label(card, text="Nowy karnet", font=("Segoe UI", 12, "bold"), foreground="#172b4d", background="white").pack(anchor="w", pady=(0, 10))
        form = tk.Frame(card, background="white")
        form.pack(fill="x")
        self.membership_customer = tk.StringVar()
        self.membership_plan = tk.StringVar(value="1 miesiąc")
        self.membership_start = tk.StringVar()
        self.membership_end = tk.StringVar()
        fields = [("Klient", self.membership_customer), ("Rodzaj karnetu", self.membership_plan), ("Data rozpoczęcia · RRRR-MM-DD", self.membership_start), ("Data zakończenia · RRRR-MM-DD", self.membership_end)]
        for column, (label, value) in enumerate(fields):
            tk.Label(form, text=label, font=("Segoe UI", 10), foreground="#475569", background="white").grid(row=0, column=column, sticky="w", padx=(0, 12), pady=(0, 5))
            if value is self.membership_customer:
                widget = ttk.Combobox(form, textvariable=value, state="readonly", style="Schedule.TCombobox")
                self.customer_box = widget
            elif value is self.membership_plan:
                widget = ttk.Combobox(form, textvariable=value, values=("1 miesiąc", "3 miesiące", "12 miesięcy", "Jednorazowy"), state="readonly", style="Schedule.TCombobox")
            else:
                widget = ttk.Entry(form, textvariable=value, style="Schedule.TEntry")
            widget.grid(row=1, column=column, sticky="ew", padx=(0, 12), pady=(0, 10))
            form.columnconfigure(column, weight=1, uniform="membership")
        actions = tk.Frame(card, background="white")
        actions.pack(fill="x", pady=(2, 0))
        tk.Button(actions, text="+  Dodaj karnet", command=self.add_membership, font=("Segoe UI", 10, "bold"), background="#2563eb", foreground="white", activebackground="#1d4ed8", activeforeground="white", relief="flat", borderwidth=0, padx=15, pady=8, cursor="hand2").pack(side="left")
        self.membership_notice = tk.StringVar()
        tk.Label(actions, textvariable=self.membership_notice, font=("Segoe UI", 10), foreground="#15803d", background="white").pack(side="left", padx=12)
        list_header = tk.Frame(tab, background="#f1f5f9")
        list_header.pack(fill="x", pady=(18, 8))
        tk.Label(list_header, text="Lista karnetów", font=("Segoe UI", 12, "bold"), foreground="#172b4d", background="#f1f5f9").pack(side="left")
        self.membership_count = tk.StringVar(value="Liczba karnetów: 0")
        tk.Label(list_header, textvariable=self.membership_count, font=("Segoe UI", 10), foreground="#64748b", background="#f1f5f9").pack(side="left", padx=12)
        ttk.Button(list_header, text="Odśwież", command=self.refresh_all, style="Schedule.TButton").pack(side="right")
        self.membership_table = self.make_styled_table(tab, ("id", "customer", "plan", "start", "end", "status"), ("ID", "Klient", "Rodzaj", "Od", "Do", "Status"), (45, 190, 125, 105, 105, 115))
        self.membership_table.tag_configure("Aktywny", foreground="#15803d", background="#f0fdf4")
        self.membership_table.tag_configure("Wygasły", foreground="#b91c1c", background="#fef2f2")
        self.membership_table.tag_configure("Zaplanowany", foreground="#1d4ed8", background="#eff6ff")
        tk.Label(tab, text="Status jest ustalany automatycznie na podstawie dat karnetu.", font=("Segoe UI", 9), foreground="#64748b", background="#f1f5f9").pack(anchor="w", pady=(8, 0))

    def make_trainers(self):
        tab = tk.Frame(self.tabs, background="#f1f5f9", padx=22, pady=12)
        self.tabs.add(tab, text="Trenerzy")
        tk.Label(tab, text="Zarządzanie trenerami", font=("Segoe UI", 22, "bold"), foreground="#172b4d", background="#f1f5f9").pack(anchor="w")
        tk.Label(tab, text="Dodaj trenera, edytuj jego dane i przypisz go do zajęć.", font=("Segoe UI", 10), foreground="#64748b", background="#f1f5f9").pack(anchor="w", pady=(3, 8))
        card = tk.Frame(tab, background="white", padx=16, pady=8, highlightbackground="#dce3ed", highlightthickness=1)
        card.pack(fill="x")
        self.selected_trainer_id = None
        self.trainer_name = tk.StringVar()
        self.trainer_specialty = tk.StringVar()
        self.trainer_notice = tk.StringVar()
        self.trainer_mode = tk.StringVar(value="Nowy trener")
        tk.Label(card, textvariable=self.trainer_mode, font=("Segoe UI", 12, "bold"), foreground="#172b4d", background="white").pack(anchor="w", pady=(0, 5))
        form = tk.Frame(card, background="white")
        form.pack(fill="x")
        for column, (label, value) in enumerate((("Imię i nazwisko *", self.trainer_name), ("Specjalizacja (opcjonalnie)", self.trainer_specialty))):
            tk.Label(form, text=label, font=("Segoe UI", 10), foreground="#475569", background="white").grid(row=0, column=column, sticky="w", pady=(0, 4))
            ttk.Entry(form, textvariable=value, style="Schedule.TEntry", width=20).grid(row=1, column=column, sticky="ew", padx=(0, 10), pady=(0, 5))
            form.columnconfigure(column, weight=1, uniform="trainer")
        actions = tk.Frame(card, background="white")
        actions.pack(fill="x")
        tk.Button(actions, text="+  Dodaj trenera", command=self.add_trainer, font=("Segoe UI", 10, "bold"), background="#2563eb", foreground="white", activebackground="#1d4ed8", activeforeground="white", relief="flat", borderwidth=0, padx=15, pady=8, cursor="hand2").pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Zapisz edycję", command=self.edit_trainer, style="Schedule.TButton").pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Wyczyść formularz", command=self.clear_trainer_form, style="Schedule.TButton").pack(side="left")
        assignment = tk.Frame(tab, background="white", padx=16, pady=8, highlightbackground="#dce3ed", highlightthickness=1)
        assignment.pack(fill="x", pady=(8, 0))
        tk.Label(assignment, text="Przypisz wybranego trenera do zajęć", font=("Segoe UI", 10, "bold"), foreground="#334155", background="white").pack(anchor="w", pady=(0, 6))
        self.trainer_class = tk.StringVar()
        self.trainer_class_box = ttk.Combobox(assignment, textvariable=self.trainer_class, state="readonly", style="Schedule.TCombobox", width=25)
        self.trainer_class_box.pack(side="left", fill="x", expand=True)
        ttk.Button(assignment, text="Przypisz trenera", command=self.assign_trainer, style="Schedule.TButton").pack(side="right", padx=(10, 0))
        tk.Label(tab, textvariable=self.trainer_notice, font=("Segoe UI", 10), foreground="#15803d", background="#f1f5f9", anchor="w").pack(fill="x", pady=(6, 0))
        header = tk.Frame(tab, background="#f1f5f9")
        header.pack(fill="x", pady=(6, 8))
        self.trainer_count = tk.StringVar()
        tk.Label(header, textvariable=self.trainer_count, font=("Segoe UI", 12, "bold"), foreground="#172b4d", background="#f1f5f9").pack(side="left")
        ttk.Button(header, text="Odśwież", command=self.refresh_all, style="Schedule.TButton").pack(side="right")
        self.trainer_table = self.make_styled_table(tab, ("id", "name", "specialty"), ("ID", "Imię i nazwisko", "Specjalizacja"), (55, 300, 300))
        self.trainer_table.configure(height=3, selectmode="browse")
        self.trainer_table.bind("<<TreeviewSelect>>", self.select_trainer)
        tk.Label(tab, text="Wybierz trenera w tabeli, aby edytować jego dane lub przypisać go do zajęć.", font=("Segoe UI", 9), foreground="#64748b", background="#f1f5f9").pack(anchor="w", pady=(6, 0))

    def clear_trainer_form(self):
        self.selected_trainer_id = None
        self.trainer_name.set("")
        self.trainer_specialty.set("")
        self.trainer_mode.set("Nowy trener")
        self.trainer_notice.set("")
        self.trainer_table.selection_remove(self.trainer_table.selection())

    def select_trainer(self, event=None):
        selected = self.trainer_table.selection()
        if not selected:
            return
        row = self.trainer_table.item(selected[0], "values")
        self.selected_trainer_id = int(row[0])
        self.trainer_name.set(row[1])
        self.trainer_specialty.set(row[2] or "")
        self.trainer_mode.set(f"Edycja trenera #{row[0]}")
        self.trainer_notice.set("")

    def make_classes(self):
        style = ttk.Style(self.root)
        style.configure("Schedule.Treeview", font=("Segoe UI", 10), rowheight=34, background="#ffffff", fieldbackground="#ffffff", foreground="#243247")
        style.configure("Schedule.Treeview.Heading", font=("Segoe UI", 10, "bold"), padding=(8, 10))
        style.map("Schedule.Treeview", background=[("selected", "#dbeafe")], foreground=[("selected", "#153e75")])
        style.configure("Schedule.TEntry", padding=6)
        style.configure("Schedule.TCombobox", padding=6)
        style.configure("Schedule.TButton", font=("Segoe UI", 10), padding=(12, 7))
        tab = tk.Frame(self.tabs, background="#f1f5f9", padx=22, pady=18)
        self.tabs.add(tab, text="Zajęcia")
        header = tk.Frame(tab, background="#f1f5f9")
        header.pack(fill="x", pady=(0, 16))
        tk.Label(header, text="Harmonogram zajęć", font=("Segoe UI", 22, "bold"), foreground="#172b4d", background="#f1f5f9").pack(anchor="w")
        tk.Label(header, text="Zaplanuj treningi i sprawdź nadchodzące terminy.", font=("Segoe UI", 10), foreground="#64748b", background="#f1f5f9").pack(anchor="w", pady=(3, 0))
        card = tk.Frame(tab, background="white", padx=18, pady=14, highlightbackground="#dce3ed", highlightthickness=1)
        card.pack(fill="x")
        tk.Label(card, text="Nowe zajęcia", font=("Segoe UI", 12, "bold"), foreground="#172b4d", background="white").pack(anchor="w", pady=(0, 10))
        form = tk.Frame(card, background="white")
        form.pack(fill="x")
        self.class_name = tk.StringVar()
        self.class_trainer = tk.StringVar()
        self.class_date = tk.StringVar()
        self.class_time = tk.StringVar()
        self.class_capacity = tk.StringVar(value="10")
        fields = [("Nazwa zajęć", self.class_name, 0, 0, 3), ("Trener", self.class_trainer, 0, 3, 3), ("Data · RRRR-MM-DD", self.class_date, 2, 0, 2), ("Godzina · GG:MM", self.class_time, 2, 2, 2), ("Limit miejsc", self.class_capacity, 2, 4, 2)]
        for label, value, row, column, span in fields:
            tk.Label(form, text=label, font=("Segoe UI", 10), foreground="#475569", background="white").grid(row=row, column=column, columnspan=span, sticky="w", padx=(0, 12), pady=(0, 5))
            if value is self.class_trainer:
                widget = ttk.Combobox(form, textvariable=value, state="readonly", style="Schedule.TCombobox", width=18)
                self.class_trainer_box = widget
            else:
                widget = ttk.Entry(form, textvariable=value, style="Schedule.TEntry", width=12)
            widget.grid(row=row + 1, column=column, columnspan=span, sticky="ew", padx=(0, 12), pady=(0, 10))
        for column in range(6):
            form.columnconfigure(column, weight=1, uniform="schedule")
        actions = tk.Frame(card, background="white")
        actions.pack(fill="x", pady=(2, 0))
        tk.Button(actions, text="+  Dodaj zajęcia", command=self.add_class, font=("Segoe UI", 10, "bold"), background="#2563eb", foreground="white", activebackground="#1d4ed8", activeforeground="white", relief="flat", borderwidth=0, padx=18, pady=9, cursor="hand2").pack(side="left")
        self.class_notice = tk.StringVar()
        tk.Label(actions, textvariable=self.class_notice, font=("Segoe UI", 10), foreground="#15803d", background="white", wraplength=440, justify="left").pack(side="left", padx=14)
        list_header = tk.Frame(tab, background="#f1f5f9")
        list_header.pack(fill="x", pady=(18, 8))
        tk.Label(list_header, text="Zaplanowane zajęcia", font=("Segoe UI", 12, "bold"), foreground="#172b4d", background="#f1f5f9").pack(side="left")
        self.class_count = tk.StringVar()
        tk.Label(list_header, textvariable=self.class_count, font=("Segoe UI", 10), foreground="#64748b", background="#f1f5f9").pack(side="left", padx=12)
        ttk.Button(list_header, text="Odśwież", command=self.refresh_all, style="Schedule.TButton").pack(side="right")
        table_frame = tk.Frame(tab, background="white")
        table_frame.pack(fill="both", expand=True)
        columns = ("id", "name", "trainer", "date", "time", "capacity", "booked")
        self.class_table = ttk.Treeview(table_frame, columns=columns, show="headings", height=5, style="Schedule.Treeview")
        for column, label, width in zip(columns, ("ID", "Zajęcia", "Trener", "Data", "Godzina", "Limit", "Zapisy"), (42, 180, 160, 110, 80, 65, 65)):
            self.class_table.heading(column, text=label)
            self.class_table.column(column, width=width, minwidth=width, stretch=column in ("name", "trainer"), anchor="w" if column in ("name", "trainer") else "center")
        self.class_table.tag_configure("alternate", background="#f1f5f9")
        self.class_table.grid(row=0, column=0, sticky="nsew")
        vertical_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.class_table.yview)
        vertical_scroll.grid(row=0, column=1, sticky="ns")
        horizontal_scroll = ttk.Scrollbar(table_frame, orient="horizontal", command=self.class_table.xview)
        horizontal_scroll.grid(row=1, column=0, sticky="ew")
        self.class_table.configure(yscrollcommand=vertical_scroll.set, xscrollcommand=horizontal_scroll.set)
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)
        self.class_empty = tk.Label(table_frame, text="Brak zaplanowanych zajęć.\nDodaj pierwsze zajęcia, korzystając z formularza powyżej.", font=("Segoe UI", 11), foreground="#64748b", background="white", justify="center")
        tk.Label(tab, text="Terminy uporządkowane według daty i godziny  •  Wszystkie pola formularza są wymagane", font=("Segoe UI", 9), foreground="#64748b", background="#f1f5f9").pack(anchor="w", pady=(8, 0))

    def make_bookings(self):
        tab = tk.Frame(self.tabs, background="#f1f5f9", padx=22, pady=18)
        self.tabs.add(tab, text="Zapisy")
        tk.Label(tab, text="Zapisy na zajęcia", font=("Segoe UI", 22, "bold"), foreground="#172b4d", background="#f1f5f9").pack(anchor="w")
        tk.Label(tab, text="Zarezerwuj miejsce i sprawdź uczestników wybranego treningu.", font=("Segoe UI", 10), foreground="#64748b", background="#f1f5f9").pack(anchor="w", pady=(3, 16))
        card = tk.Frame(tab, background="white", padx=18, pady=14, highlightbackground="#dce3ed", highlightthickness=1)
        card.pack(fill="x")
        self.booking_customer = tk.StringVar()
        self.booking_class = tk.StringVar()
        self.booking_notice = tk.StringVar()
        for row, (label, value) in enumerate((("Klient", self.booking_customer), ("Dostępne zajęcia · wolne miejsca", self.booking_class))):
            tk.Label(card, text=label, font=("Segoe UI", 10), foreground="#475569", background="white").grid(row=row * 2, column=0, sticky="w", pady=(0, 5))
            box = ttk.Combobox(card, textvariable=value, state="readonly", style="Schedule.TCombobox", width=30)
            box.grid(row=row * 2 + 1, column=0, sticky="ew", pady=(0, 10))
            if row == 0:
                self.booking_customer_box = box
            else:
                self.booking_class_box = box
        card.columnconfigure(0, weight=1)
        tk.Button(card, text="+  Zapisz klienta", command=self.add_booking, font=("Segoe UI", 10, "bold"), background="#2563eb", foreground="white", activebackground="#1d4ed8", activeforeground="white", relief="flat", borderwidth=0, padx=18, pady=9, cursor="hand2").grid(row=4, column=0, sticky="w")
        tk.Label(card, textvariable=self.booking_notice, font=("Segoe UI", 10), foreground="#15803d", background="white", anchor="w").grid(row=5, column=0, sticky="ew", pady=(8, 0))
        filters = tk.Frame(tab, background="#f1f5f9")
        filters.pack(fill="x", pady=(16, 8))
        tk.Label(filters, text="Uczestnicy", font=("Segoe UI", 12, "bold"), foreground="#172b4d", background="#f1f5f9").pack(side="left", padx=(0, 12))
        self.participant_class = tk.StringVar(value="Wszystkie zajęcia")
        self.participant_class_box = ttk.Combobox(filters, textvariable=self.participant_class, state="readonly", style="Schedule.TCombobox", width=30)
        self.participant_class_box.pack(side="left", fill="x", expand=True)
        self.participant_class_box.bind("<<ComboboxSelected>>", self.refresh_participants)
        ttk.Button(filters, text="Odśwież", command=self.refresh_all, style="Schedule.TButton").pack(side="right", padx=(12, 0))
        self.booking_table = self.make_styled_table(tab, ("id", "customer", "class", "date", "time"), ("ID zapisu", "Klient", "Zajęcia", "Data", "Godzina"), (70, 200, 190, 110, 85))
        self.participant_count = tk.StringVar()
        tk.Label(tab, textvariable=self.participant_count, font=("Segoe UI", 9), foreground="#64748b", background="#f1f5f9").pack(anchor="w", pady=(8, 0))

    def refresh_booking_choices(self, customers, classes):
        selected_class = getattr(self, "booking_classes", {}).get(self.booking_class.get())
        self.booking_customers = {f"{row[0]} - {row[1]} ({row[2]})": row[0] for row in customers}
        self.booking_customer_box["values"] = list(self.booking_customers)
        if self.booking_customer.get() not in self.booking_customers:
            self.booking_customer.set("")
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        self.booking_classes = {f"{row[0]} - {row[1]} | {row[3]} {row[4]} | wolne: {row[5] - row[6]}/{row[5]}": row[0] for row in classes if row[6] < row[5] and f"{row[3]} {row[4]}" > now}
        self.booking_class_box["values"] = list(self.booking_classes)
        self.booking_class.set(next((label for label, class_id in self.booking_classes.items() if class_id == selected_class), ""))
        self.participant_classes = {f"{row[0]} - {row[1]} | {row[3]} {row[4]}": row[0] for row in classes}
        self.participant_class_box["values"] = ["Wszystkie zajęcia", *self.participant_classes]
        if self.participant_class.get() not in self.participant_classes:
            self.participant_class.set("Wszystkie zajęcia")
        if not self.booking_classes:
            self.booking_notice.set("Brak nadchodzących zajęć z wolnymi miejscami.")

    def refresh_participants(self, event=None):
        class_id = self.participant_classes.get(self.participant_class.get())
        db = connect_db()
        try:
            rows = db.execute("SELECT bookings.id, customers.name, classes.name, classes.class_date, classes.class_time FROM bookings JOIN customers ON customers.id = bookings.customer_id JOIN classes ON classes.id = bookings.class_id WHERE (? IS NULL OR classes.id = ?) ORDER BY classes.class_date, classes.class_time, customers.name, bookings.id", (class_id, class_id)).fetchall()
        finally:
            db.close()
        self.fill_table(self.booking_table, rows)
        for index, item in enumerate(self.booking_table.get_children()):
            self.booking_table.item(item, tags=("alternate",) if index % 2 else ())
        self.participant_count.set(f"Liczba zapisów: {len(rows)}" if rows else "Brak zapisanych uczestników.")

    def fill_table(self, table, rows):
        for item in table.get_children():
            table.delete(item)
        for row in rows:
            table.insert("", "end", values=row)

    def refresh_all(self):
        db = connect_db()
        customers = get_customers()
        trainers = db.execute("SELECT id, name, specialty FROM trainers ORDER BY name").fetchall()
        memberships = get_memberships()
        classes = db.execute("SELECT classes.id, classes.name, COALESCE(trainers.name, ''), classes.class_date, classes.class_time, classes.capacity, COUNT(bookings.id) FROM classes LEFT JOIN trainers ON trainers.id = classes.trainer_id LEFT JOIN bookings ON bookings.class_id = classes.id GROUP BY classes.id ORDER BY classes.class_date, classes.class_time").fetchall()
        db.close()
        self.fill_table(self.customer_table, customers)
        for index, item in enumerate(self.customer_table.get_children()):
            self.customer_table.item(item, tags=("alternate",) if index % 2 else ())
        self.customer_count.set(f"Liczba klientów: {len(customers)}")
        self.fill_table(self.trainer_table, trainers)
        for index, item in enumerate(self.trainer_table.get_children()):
            self.trainer_table.item(item, tags=("alternate",) if index % 2 else ())
        self.trainer_count.set(f"Lista trenerów · {len(trainers)}")
        if self.selected_trainer_id is not None and not any(row[0] == self.selected_trainer_id for row in trainers):
            self.clear_trainer_form()
        selected_class = getattr(self, "trainer_classes", {}).get(self.trainer_class.get())
        self.trainer_classes = {f"{row[0]} - {row[1]} | {row[3]} {row[4]} | {row[2] or 'Bez trenera'}": row[0] for row in classes}
        self.trainer_class_box["values"] = list(self.trainer_classes)
        self.trainer_class.set(next((label for label, value in self.trainer_classes.items() if value == selected_class), ""))
        self.fill_table(self.membership_table, memberships)
        for item in self.membership_table.get_children():
            values = self.membership_table.item(item, "values")
            self.membership_table.item(item, tags=(values[5],))
        self.membership_count.set(f"Liczba karnetów: {len(memberships)}")
        self.fill_table(self.class_table, classes)
        for index, item in enumerate(self.class_table.get_children()):
            self.class_table.item(item, tags=("alternate",) if index % 2 else ())
        self.class_count.set(f"Liczba zajęć: {len(classes)}")
        if classes:
            self.class_empty.place_forget()
        else:
            self.class_empty.place(relx=0.5, rely=0.55, anchor="center")
        self.refresh_booking_choices(customers, classes)
        self.refresh_participants()
        self.class_trainers = {f"{row[0]} - {row[1]}": row[0] for row in trainers}
        self.class_trainer_box["values"] = list(self.class_trainers)
        if self.class_trainer.get() not in self.class_trainers:
            self.class_trainer.set("")
        self.customer_box["values"] = [f"{row[0]} - {row[1]}" for row in customers]
        self.refresh_accounts()
        self.refresh_reports()

    def add_customer(self):
        name = self.customer_name.get().strip()
        email = self.customer_email.get().strip()
        phone = self.customer_phone.get().strip()
        if not name or "@" not in email:
            messagebox.showerror("Błąd", "Podaj imię, nazwisko i poprawny e-mail.")
            return
        try:
            add_customer(name, email, phone)
            self.customer_name.set("")
            self.customer_email.set("")
            self.customer_phone.set("")
            self.refresh_all()
            self.customer_notice.set("Klient został dodany.")
        except sqlite3.IntegrityError:
            messagebox.showerror("Błąd", "Klient z takim e-mailem już istnieje.")

    def select_customer(self, event):
        selected = self.customer_table.selection()
        if selected:
            row = self.customer_table.item(selected[0], "values")
            self.customer_name.set(row[1])
            self.customer_email.set(row[2])
            self.customer_phone.set(row[3] or "")

    def edit_customer(self):
        selected = self.customer_table.selection()
        if not selected:
            messagebox.showerror("Błąd", "Wybierz klienta z listy.")
            return
        row = self.customer_table.item(selected[0], "values")
        name = self.customer_name.get().strip()
        email = self.customer_email.get().strip()
        phone = self.customer_phone.get().strip()
        if not name or "@" not in email:
            messagebox.showerror("Błąd", "Podaj imię, nazwisko i poprawny e-mail.")
            return
        try:
            edit_customer(row[0], name, email, phone)
            self.refresh_all()
            self.customer_notice.set("Dane klienta zostały zapisane.")
        except sqlite3.IntegrityError:
            messagebox.showerror("Błąd", "Ten e-mail jest już używany.")

    def delete_customer(self):
        selected = self.customer_table.selection()
        if not selected:
            messagebox.showerror("Błąd", "Wybierz klienta z listy.")
            return
        row = self.customer_table.item(selected[0], "values")
        if messagebox.askyesno("Potwierdzenie", "Usunąć wybranego klienta i jego zapisy?"):
            delete_customer(row[0])
            self.refresh_all()
            self.customer_notice.set("Klient został usunięty.")

    def add_membership(self):
        customer = self.membership_customer.get().split(" - ")[0]
        start = self.membership_start.get().strip()
        end = self.membership_end.get().strip()
        try:
            add_membership(int(customer), self.membership_plan.get(), start, end)
            self.membership_start.set("")
            self.membership_end.set("")
            self.refresh_all()
            self.membership_notice.set("Karnet został dodany.")
        except (ValueError, sqlite3.IntegrityError):
            messagebox.showerror("Błąd", "Sprawdź klienta i daty karnetu.")

    def add_trainer(self):
        self.save_trainer()

    def edit_trainer(self):
        if self.selected_trainer_id is None:
            messagebox.showerror("Błąd", "Wybierz trenera z tabeli, aby edytować jego dane.")
            return
        self.save_trainer(self.selected_trainer_id)

    def save_trainer(self, trainer_id=None):
        self.trainer_notice.set("")
        name = self.trainer_name.get().strip()
        specialty = self.trainer_specialty.get().strip()
        if not name:
            messagebox.showerror("Błąd", "Podaj imię i nazwisko trenera.")
            return
        db = None
        try:
            db = connect_db()
            if trainer_id is None:
                db.execute("INSERT INTO trainers (name, specialty) VALUES (?, ?)", (name, specialty))
            else:
                result = db.execute("UPDATE trainers SET name = ?, specialty = ? WHERE id = ?", (name, specialty, trainer_id))
                if result.rowcount == 0:
                    raise ValueError("Wybrany trener już nie istnieje. Odśwież listę.")
            db.commit()
        except ValueError as error:
            messagebox.showerror("Błąd", str(error))
            return
        except sqlite3.Error:
            messagebox.showerror("Błąd", "Nie udało się zapisać danych trenera. Sprawdź dostęp do bazy.")
            return
        finally:
            if db is not None:
                db.close()
        self.clear_trainer_form()
        self.refresh_all()
        self.trainer_notice.set("Trener został dodany." if trainer_id is None else "Dane trenera zostały zapisane.")

    def assign_trainer(self):
        self.trainer_notice.set("")
        trainer_id = self.selected_trainer_id
        class_id = self.trainer_classes.get(self.trainer_class.get())
        if trainer_id is None:
            messagebox.showerror("Błąd", "Wybierz trenera z tabeli.")
            return
        if class_id is None:
            messagebox.showerror("Błąd", "Wybierz zajęcia z listy.")
            return
        db = None
        try:
            db = connect_db()
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT id FROM trainers WHERE id = ?", (trainer_id,)).fetchone() is None:
                raise ValueError("Wybrany trener już nie istnieje. Odśwież listę.")
            result = db.execute("UPDATE classes SET trainer_id = ? WHERE id = ?", (trainer_id, class_id))
            if result.rowcount == 0:
                raise ValueError("Wybrane zajęcia już nie istnieją. Odśwież listę.")
            db.commit()
        except ValueError as error:
            messagebox.showerror("Błąd", str(error))
            return
        except sqlite3.Error:
            messagebox.showerror("Błąd", "Nie udało się przypisać trenera. Sprawdź dostęp do bazy.")
            return
        finally:
            if db is not None:
                db.close()
        self.refresh_all()
        self.trainer_notice.set("Trener został przypisany do zajęć.")

    def add_class(self):
        self.class_notice.set("")
        db = None
        try:
            name = self.class_name.get().strip()
            class_date = self.class_date.get().strip()
            class_time = self.class_time.get().strip()
            if not name:
                raise ValueError("Podaj nazwę zajęć.")
            try:
                parsed_date = date.fromisoformat(class_date)
                if parsed_date.isoformat() != class_date:
                    raise ValueError
            except ValueError:
                raise ValueError("Podaj poprawną datę w formacie RRRR-MM-DD.")
            try:
                parsed_time = time.fromisoformat(class_time)
                if parsed_time.strftime("%H:%M") != class_time:
                    raise ValueError
            except ValueError:
                raise ValueError("Podaj poprawną godzinę w formacie GG:MM (00:00–23:59).")
            try:
                capacity = int(self.class_capacity.get())
                if capacity < 1:
                    raise ValueError
            except ValueError:
                raise ValueError("Limit miejsc musi być liczbą całkowitą większą od zera.")
            trainer_id = self.class_trainers.get(self.class_trainer.get())
            db = connect_db()
            if trainer_id is None or db.execute("SELECT id FROM trainers WHERE id = ?", (trainer_id,)).fetchone() is None:
                raise ValueError("Wybierz istniejącego trenera z listy.")
            db.execute("INSERT INTO classes (name, trainer_id, class_date, class_time, capacity) VALUES (?, ?, ?, ?, ?)", (name, trainer_id, class_date, class_time, capacity))
            db.commit()
        except ValueError as error:
            messagebox.showerror("Błąd", str(error))
            return
        except sqlite3.Error:
            messagebox.showerror("Błąd", "Nie udało się zapisać zajęć. Sprawdź dostęp do bazy i wybranego trenera.")
            return
        finally:
            if db is not None:
                db.close()
        self.class_name.set("")
        self.class_date.set("")
        self.class_time.set("")
        self.class_capacity.set("10")
        self.refresh_all()
        self.class_notice.set("Zajęcia zostały dodane do harmonogramu.")

    def add_booking(self):
        self.booking_notice.set("")
        customer_id = self.booking_customers.get(self.booking_customer.get())
        class_id = self.booking_classes.get(self.booking_class.get())
        if customer_id is None:
            messagebox.showerror("Błąd", "Wybierz klienta z listy.")
            return
        if class_id is None:
            messagebox.showerror("Błąd", "Wybierz dostępne zajęcia z listy.")
            return
        try:
            reserve_class(customer_id, class_id)
        except ValueError as error:
            self.refresh_all()
            messagebox.showerror("Błąd", str(error))
            return
        except sqlite3.Error:
            messagebox.showerror("Błąd", "Nie udało się zapisać klienta. Odśwież listę i spróbuj ponownie.")
            return
        self.participant_class.set(next((label for label, value in self.participant_classes.items() if value == class_id), "Wszystkie zajęcia"))
        self.refresh_all()
        self.booking_notice.set("Klient został zapisany na zajęcia.")


class LoginScreen:
    def __init__(self, root):
        self.root = root
        self.show_login()

    def clear_window(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def show_login(self, register=None):
        self.clear_window()
        self.first_account = not has_users()
        self.registering = self.first_account if register is None else register
        self.root.title("GymManager - logowanie")
        self.root.geometry("920x700")
        self.root.minsize(860, 700)
        page = tk.Frame(self.root, background="#f1f5f9")
        page.pack(fill="both", expand=True)
        sidebar = tk.Frame(page, background="#14243b", width=300, padx=32, pady=36)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        logo = tk.Canvas(sidebar, width=48, height=48, background="#2563eb", highlightthickness=0)
        logo.pack(anchor="w", pady=(0, 18))
        logo.create_line(13, 24, 35, 24, fill="white", width=4)
        for x, top, bottom in ((12, 17, 31), (17, 13, 35), (31, 13, 35), (36, 17, 31)):
            logo.create_line(x, top, x, bottom, fill="white", width=4)
        tk.Label(sidebar, text="GymManager", font=("Segoe UI", 24, "bold"), background="#14243b", foreground="white").pack(anchor="w")
        tk.Label(sidebar, text="Twoja siłownia. Jeden system.", font=("Segoe UI", 10), background="#14243b", foreground="#a8b9ce").pack(anchor="w", pady=(8, 40))
        tk.Frame(sidebar, background="#365171", height=2, width=40).pack(anchor="w", pady=(0, 24))
        tk.Label(sidebar, text="Więcej czasu\nna dobry trening.", font=("Segoe UI", 21, "bold"), justify="left", background="#14243b", foreground="white").pack(anchor="w")
        tk.Label(sidebar, text="Klienci, karnety i zajęcia\nzawsze pod ręką.", font=("Segoe UI", 11), justify="left", background="#14243b", foreground="#a8b9ce").pack(anchor="w", pady=(14, 0))
        tk.Label(sidebar, text="SYSTEM ZARZĄDZANIA SIŁOWNIĄ", font=("Segoe UI", 8, "bold"), background="#14243b", foreground="#a8b9ce").pack(side="bottom", anchor="w")
        content = tk.Frame(page, background="#f1f5f9", padx=36, pady=20)
        content.pack(side="left", fill="both", expand=True)
        card = tk.Frame(content, background="white", highlightbackground="#dce3ed", highlightthickness=1, padx=30, pady=22)
        card.pack(fill="x", expand=True)
        choices = tk.Frame(card, background="white")
        choices.pack(fill="x", pady=(0, 20))
        for column, (text, register) in enumerate((("Zaloguj się", False), ("Zarejestruj się", True))):
            selected = self.registering == register
            tk.Button(choices, text=text, command=lambda mode=register: self.show_login(mode), font=("Segoe UI", 10, "bold"), background="#2563eb" if selected else "#eff6ff", foreground="white" if selected else "#2563eb", activebackground="#1d4ed8", activeforeground="white", relief="flat", borderwidth=0, pady=10, cursor="hand2").grid(row=0, column=column, sticky="ew", padx=(0, 4) if column == 0 else (4, 0))
            choices.columnconfigure(column, weight=1, uniform="login_choices")
        if not self.registering:
            self.login_role = tk.StringVar(master=self.root, value=getattr(self, "selected_login_role", "admin"))
            role_choices = tk.Frame(card, background="white")
            role_choices.pack(fill="x", pady=(0, 16))
            for role, label in (("admin", "Administrator"), ("client", "Użytkownik")):
                tk.Radiobutton(role_choices, text=label, value=role, variable=self.login_role, command=lambda value=role: setattr(self, "selected_login_role", value), font=("Segoe UI", 10, "bold"), background="white", foreground="#2563eb", activebackground="white", selectcolor="white", padx=12, pady=8, cursor="hand2").pack(side="left", padx=(0, 8))
        badge = "REJESTRACJA KONTA" if self.registering else "LOGOWANIE"
        tk.Label(card, text=badge, font=("Segoe UI", 9, "bold"), foreground="#2563eb", background="white").pack(anchor="w", pady=(0, 12))
        title = ("Utwórz pierwsze konto" if self.first_account else "Utwórz konto") if self.registering else "Witaj ponownie"
        tk.Label(card, text=title, font=("Segoe UI", 23, "bold"), foreground="#172b4d", background="white").pack(anchor="w")
        subtitle = "Ustal dane, których użyjesz do logowania." if self.registering else "Zaloguj się, aby otworzyć swój panel."
        tk.Label(card, text=subtitle, font=("Segoe UI", 10), foreground="#64748b", background="white", wraplength=370, justify="left").pack(anchor="w", pady=(6, 16))
        self.login = tk.StringVar(master=self.root)
        self.password = tk.StringVar(master=self.root)
        self.notice = tk.StringVar(master=self.root)
        login_entry = self.make_login_field(card, "Login", self.login)
        self.password_entry = self.make_login_field(card, "Hasło", self.password, show="*")
        self.show_password = tk.BooleanVar(master=self.root, value=False)
        tk.Checkbutton(card, text="Pokaż hasło", variable=self.show_password, command=self.toggle_password, font=("Segoe UI", 10), background="white", foreground="#475569", activebackground="white", activeforeground="#172b4d", selectcolor="white", cursor="hand2", padx=0, highlightthickness=0, borderwidth=0).pack(anchor="w", pady=(0, 16))
        action = "Utwórz konto" if self.registering else "Zaloguj się"
        button = tk.Button(card, text=action, command=self.submit, font=("Segoe UI", 11, "bold"), background="#2563eb", foreground="white", activebackground="#1d4ed8", activeforeground="white", relief="flat", borderwidth=0, pady=12, cursor="hand2", highlightthickness=2, highlightbackground="white", highlightcolor="#93c5fd")
        button.pack(fill="x")
        button.bind("<Enter>", lambda event: button.configure(background="#1d4ed8"))
        button.bind("<Leave>", lambda event: button.configure(background="#2563eb"))
        self.notice_label = tk.Label(card, textvariable=self.notice, foreground="#b91c1c", background="white", font=("Segoe UI", 10), wraplength=360, justify="left", anchor="w", height=2)
        self.notice_label.pack(fill="x", pady=(10, 0))
        tk.Label(content, text="Pierwsze konto jest kontem administratora.\nKolejne konta otrzymują dostęp do panelu klienta.", font=("Segoe UI", 9), background="#f1f5f9", foreground="#64748b", justify="center").pack(pady=(16, 0))
        login_entry.bind("<Return>", lambda event: self.submit())
        self.password_entry.bind("<Return>", lambda event: self.submit())
        login_entry.focus_set()

    def make_login_field(self, parent, label, value, show=""):
        tk.Label(parent, text=label, font=("Segoe UI", 10, "bold"), background="white", foreground="#334155").pack(anchor="w", pady=(0, 6))
        frame = tk.Frame(parent, background="white", highlightbackground="#cbd5e1", highlightcolor="#2563eb", highlightthickness=1)
        frame.pack(fill="x", pady=(0, 16))
        entry = tk.Entry(frame, textvariable=value, show=show, font=("Segoe UI", 12), background="white", foreground="#172b4d", insertbackground="#172b4d", relief="flat", borderwidth=0, width=20)
        entry.pack(fill="x", padx=12, pady=10)
        entry.bind("<FocusIn>", lambda event: frame.configure(highlightbackground="#2563eb"))
        entry.bind("<FocusOut>", lambda event: frame.configure(highlightbackground="#cbd5e1"))
        return entry

    def toggle_password(self):
        self.password_entry.configure(show="" if self.show_password.get() else "*")

    def open_main(self):
        db = connect_db()
        try:
            user = db.execute("SELECT id, role FROM users WHERE login = ?", (self.login.get().strip(),)).fetchone()
        finally:
            db.close()
        if user is None:
            return
        self.password.set("")
        self.clear_window()
        if user[1] == "admin":
            GymManager(self.root, self.show_login)
        else:
            ClientPortal(self.root, user[0], connect_db, self.show_login)

    def submit(self):
        self.notice_label.configure(foreground="#b91c1c")
        login = self.login.get().strip()
        password = self.password.get()
        if not login or not password.strip():
            self.notice.set("Podaj login i hasło.")
            return
        try:
            if self.registering:
                create_account(login, password)
                self.show_login(False)
                self.login.set(login)
                self.notice_label.configure(foreground="#15803d")
                self.notice.set("Konto utworzone. Zaloguj się.")
                return
            if not authenticate(login, password):
                self.password.set("")
                self.notice.set("Nieprawidłowy login lub hasło.")
                return
            db = connect_db()
            try:
                account = db.execute("SELECT role FROM users WHERE login = ?", (login,)).fetchone()
            finally:
                db.close()
            if account is None or account[0] != self.login_role.get():
                self.password.set("")
                self.notice.set("To konto ma inną rolę. Wybierz właściwy typ konta.")
                return
        except ValueError as error:
            self.notice.set(str(error))
            return
        except sqlite3.Error:
            self.notice.set("Nie udało się odczytać lub zapisać konta. Sprawdź dostęp do bazy.")
            return
        self.open_main()


def main():
    create_tables()
    root = tk.Tk()
    LoginScreen(root)
    root.mainloop()


if __name__ == "__main__":
    main()
