import sqlite3
import tkinter as tk
from datetime import datetime
from tkinter import ttk


def get_client_data(connect_db, user_id):
    db = connect_db()
    try:
        customer = db.execute("SELECT customers.id, customers.name FROM users JOIN customers ON customers.id = users.customer_id WHERE users.id = ? AND users.role = 'client'", (user_id,)).fetchone()
        if customer is None:
            return None, None, [], []
        memberships = db.execute("SELECT plan, start_date, end_date, CASE WHEN start_date > date('now') THEN 'Zaplanowany' WHEN end_date >= date('now') THEN 'Aktywny' ELSE 'Wygasły' END FROM memberships WHERE customer_id = ? ORDER BY end_date DESC, id DESC", (customer[0],)).fetchall()
        bookings = db.execute("SELECT bookings.id, classes.name, COALESCE(trainers.name, ''), classes.class_date, classes.class_time FROM bookings JOIN classes ON classes.id = bookings.class_id LEFT JOIN trainers ON trainers.id = classes.trainer_id WHERE bookings.customer_id = ? ORDER BY classes.class_date, classes.class_time, bookings.id", (customer[0],)).fetchall()
        return customer[0], customer[1], memberships, bookings
    finally:
        db.close()


def get_available_classes(connect_db):
    db = connect_db()
    try:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        return db.execute("SELECT classes.id, classes.name, COALESCE(trainers.name, ''), classes.class_date, classes.class_time, classes.capacity - COUNT(bookings.id) FROM classes LEFT JOIN trainers ON trainers.id = classes.trainer_id LEFT JOIN bookings ON bookings.class_id = classes.id WHERE classes.class_date || ' ' || classes.class_time > ? GROUP BY classes.id HAVING classes.capacity - COUNT(bookings.id) > 0 ORDER BY classes.class_date, classes.class_time", (now,)).fetchall()
    finally:
        db.close()


def book_client_class(connect_db, user_id, class_id):
    db = connect_db()
    try:
        db.execute("BEGIN IMMEDIATE")
        customer = db.execute("SELECT customer_id FROM users WHERE id = ? AND role = 'client'", (user_id,)).fetchone()
        if customer is None or customer[0] is None:
            raise ValueError("Poproś administratora o przypisanie konta do klienta.")
        active = db.execute("SELECT 1 FROM memberships WHERE customer_id = ? AND start_date <= date('now') AND end_date >= date('now') LIMIT 1", (customer[0],)).fetchone()
        if active is None:
            raise ValueError("Do zapisu wymagany jest aktywny karnet.")
        item = db.execute("SELECT class_date, class_time, capacity FROM classes WHERE id = ?", (class_id,)).fetchone()
        if item is None or f"{item[0]} {item[1]}" <= datetime.now().strftime("%Y-%m-%d %H:%M"):
            raise ValueError("Te zajęcia nie są już dostępne.")
        if db.execute("SELECT 1 FROM bookings WHERE customer_id = ? AND class_id = ?", (customer[0], class_id)).fetchone():
            raise ValueError("Jesteś już zapisany na te zajęcia.")
        count = db.execute("SELECT COUNT(*) FROM bookings WHERE class_id = ?", (class_id,)).fetchone()[0]
        if count >= item[2]:
            raise ValueError("Brak wolnych miejsc na te zajęcia.")
        db.execute("INSERT INTO bookings (customer_id, class_id) VALUES (?, ?)", (customer[0], class_id))
        db.commit()
    finally:
        db.close()


def cancel_client_booking(connect_db, user_id, booking_id):
    db = connect_db()
    try:
        db.execute("BEGIN IMMEDIATE")
        result = db.execute("DELETE FROM bookings WHERE id = ? AND customer_id = (SELECT customer_id FROM users WHERE id = ? AND role = 'client') AND class_id IN (SELECT id FROM classes WHERE class_date || ' ' || class_time > ?)", (booking_id, user_id, datetime.now().strftime("%Y-%m-%d %H:%M")))
        if result.rowcount == 0:
            raise ValueError("Nie można anulować tego zapisu.")
        db.commit()
    finally:
        db.close()


class ClientPortal:
    def __init__(self, root, user_id, connect_db, on_logout):
        self.root = root
        self.user_id = user_id
        self.connect_db = connect_db
        root.title("GymManager - panel klienta")
        root.geometry("1080x820")
        root.minsize(900, 700)
        root.configure(background="#eaf0f6")
        toolbar = tk.Frame(root, background="#14243b", padx=24, pady=14)
        toolbar.pack(fill="x")
        tk.Label(toolbar, text="G", font=("Segoe UI", 17, "bold"), background="#2563eb", foreground="white", width=3, height=1).pack(side="left", padx=(0, 12))
        brand = tk.Frame(toolbar, background="#14243b")
        brand.pack(side="left")
        tk.Label(brand, text="GymManager", font=("Segoe UI", 16, "bold"), background="#14243b", foreground="white").pack(anchor="w")
        tk.Label(brand, text="PANEL KLIENTA", font=("Segoe UI", 8, "bold"), background="#14243b", foreground="#a8b9ce").pack(anchor="w", pady=(2, 0))
        tk.Button(toolbar, text="Wyloguj", command=on_logout, font=("Segoe UI", 10, "bold"), background="#263d5a", foreground="white", activebackground="#365171", activeforeground="white", relief="flat", borderwidth=0, padx=14, pady=8, cursor="hand2").pack(side="right")
        tk.Button(toolbar, text="Odśwież", command=self.refresh, font=("Segoe UI", 10), background="#1e3a5f", foreground="white", activebackground="#365171", activeforeground="white", relief="flat", borderwidth=0, padx=14, pady=8, cursor="hand2").pack(side="right", padx=10)
        style = ttk.Style(root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Portal.Treeview", font=("Segoe UI", 10), rowheight=32, background="#ffffff", fieldbackground="#ffffff", foreground="#243247", borderwidth=0)
        style.configure("Portal.Treeview.Heading", font=("Segoe UI", 10, "bold"), padding=(9, 8), background="#f8fafc", foreground="#334155", relief="flat")
        style.map("Portal.Treeview", background=[("selected", "#dbeafe")], foreground=[("selected", "#153e75")])
        page = tk.Frame(root, background="#f1f5f9", padx=22, pady=16)
        page.pack(fill="both", expand=True)
        self.greeting = tk.StringVar(master=root)
        self.notice = tk.StringVar(master=root)
        self.membership_notice = tk.StringVar(master=root)
        self.booking_notice = tk.StringVar(master=root)
        tk.Label(page, textvariable=self.greeting, font=("Segoe UI", 22, "bold"), background="#f1f5f9", foreground="#172b4d").pack(anchor="w")
        tk.Label(page, textvariable=self.notice, font=("Segoe UI", 10), background="#f1f5f9", foreground="#475569", wraplength=900, justify="left").pack(anchor="w", pady=(5, 12))
        self.membership_table = self.make_table(page, "Moje karnety", ("plan", "start", "end", "status"), ("Rodzaj", "Ważny od", "Data wygaśnięcia", "Status"))
        tk.Label(page, textvariable=self.membership_notice, background="#f1f5f9", foreground="#64748b", font=("Segoe UI", 9)).pack(anchor="w", pady=(2, 10))
        self.booking_table = self.make_table(page, "Moje zapisy na zajęcia", ("booking_id", "name", "trainer", "date", "time"), ("ID", "Zajęcia", "Trener", "Data", "Godzina"))
        self.booking_table.column("booking_id", width=0, minwidth=0, stretch=False)
        self.booking_table.configure(displaycolumns=("name", "trainer", "date", "time"))
        actions = tk.Frame(page, background="#f1f5f9")
        actions.pack(fill="x", pady=(6, 12))
        ttk.Button(actions, text="Anuluj wybrany zapis", command=self.cancel_booking, style="Portal.TButton").pack(side="left")
        self.booking_notice_label = tk.Label(actions, textvariable=self.booking_notice, background="#f1f5f9", foreground="#64748b", font=("Segoe UI", 9))
        self.booking_notice_label.pack(side="left", padx=12)
        self.available_table = self.make_table(page, "Dostępne zajęcia", ("class_id", "name", "trainer", "date", "time", "places"), ("ID", "Zajęcia", "Trener", "Data", "Godzina", "Wolne miejsca"))
        self.available_table.column("class_id", width=0, minwidth=0, stretch=False)
        self.available_table.configure(displaycolumns=("name", "trainer", "date", "time", "places"))
        ttk.Button(page, text="Zapisz się na wybrane zajęcia", command=self.book_class, style="Portal.TButton").pack(anchor="w", pady=(6, 0))
        style.configure("Portal.TButton", font=("Segoe UI", 10, "bold"), padding=(13, 8))
        self.refresh()

    def make_table(self, parent, title, columns, labels):
        card = tk.Frame(parent, background="white", padx=14, pady=10, highlightbackground="#dce3ed", highlightthickness=1)
        card.pack(fill="both", expand=True, pady=(0, 8))
        tk.Label(card, text=title, font=("Segoe UI", 12, "bold"), background="white", foreground="#172b4d").pack(anchor="w", pady=(0, 7))
        frame = ttk.Frame(card)
        frame.pack(fill="both", expand=True)
        table = ttk.Treeview(frame, columns=columns, show="headings", height=3, style="Portal.Treeview")
        for column, label in zip(columns, labels):
            table.heading(column, text=label)
            table.column(column, width=150, minwidth=80)
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=table.yview)
        scrollbar.pack(side="right", fill="y")
        table.configure(yscrollcommand=scrollbar.set)
        table.pack(fill="both", expand=True)
        return table

    def book_class(self):
        selected = self.available_table.selection()
        if not selected:
            self.booking_notice.set("Wybierz zajęcia z listy.")
            return
        class_id = int(self.available_table.item(selected[0], "values")[0])
        try:
            book_client_class(self.connect_db, self.user_id, class_id)
        except (ValueError, sqlite3.Error) as error:
            self.booking_notice.set(str(error) if isinstance(error, ValueError) else "Nie udało się wykonać zapisu.")
            return
        self.booking_notice.set("Zapisano na zajęcia.")
        self.refresh()

    def cancel_booking(self):
        selected = self.booking_table.selection()
        if not selected:
            self.booking_notice.set("Wybierz zapis, który chcesz anulować.")
            return
        booking_id = int(self.booking_table.item(selected[0], "values")[0])
        try:
            cancel_client_booking(self.connect_db, self.user_id, booking_id)
        except (ValueError, sqlite3.Error) as error:
            self.booking_notice.set(str(error) if isinstance(error, ValueError) else "Nie udało się anulować zapisu.")
            return
        self.booking_notice.set("Zapis został anulowany.")
        self.refresh()

    def refresh(self):
        for table in (self.membership_table, self.booking_table, self.available_table):
            for item in table.get_children():
                table.delete(item)
        self.greeting.set("Twój panel")
        self.notice.set("")
        self.membership_notice.set("")
        self.booking_notice.set("")
        try:
            customer_id, name, memberships, bookings = get_client_data(self.connect_db, self.user_id)
            available = get_available_classes(self.connect_db)
        except sqlite3.Error:
            self.notice.set("Nie udało się odczytać danych. Spróbuj ponownie przyciskiem Odśwież.")
            return
        if name is None:
            self.notice.set("Twoje konto nie jest powiązane z klientem. Poproś administratora o przypisanie konta.")
            return
        self.greeting.set(f"Witaj, {name}")
        self.notice.set("Sprawdź karnety, zapisy i wolne miejsca na zajęciach.")
        for row in memberships:
            self.membership_table.insert("", "end", values=row)
        for row in bookings:
            self.booking_table.insert("", "end", values=row)
        for row in available:
            self.available_table.insert("", "end", values=row)
        self.membership_notice.set("Karnet jest aktywny również w dniu wygaśnięcia." if memberships else "Nie masz jeszcze przypisanego karnetu.")
        self.booking_notice.set(f"Liczba zapisów: {len(bookings)}" if bookings else "Nie masz jeszcze zapisów na zajęcia.")
