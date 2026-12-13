import sqlite3
import tkinter as tk
from tkinter import ttk


def get_client_data(connect_db, user_id):
    db = connect_db()
    try:
        db.execute("BEGIN")
        customer = db.execute("SELECT customers.id, customers.name FROM users JOIN customers ON customers.id = users.customer_id WHERE users.id = ? AND users.role = 'client'", (user_id,)).fetchone()
        if customer is None:
            return None, [], []
        memberships = db.execute("SELECT plan, start_date, end_date, CASE WHEN start_date > date('now') THEN 'Zaplanowany' WHEN end_date >= date('now') THEN 'Aktywny' ELSE 'Wygasły' END FROM memberships WHERE customer_id = ? ORDER BY end_date DESC, id DESC", (customer[0],)).fetchall()
        bookings = db.execute("SELECT classes.name, COALESCE(trainers.name, ''), classes.class_date, classes.class_time FROM bookings JOIN classes ON classes.id = bookings.class_id LEFT JOIN trainers ON trainers.id = classes.trainer_id WHERE bookings.customer_id = ? ORDER BY classes.class_date, classes.class_time, bookings.id", (customer[0],)).fetchall()
        return customer[1], memberships, bookings
    finally:
        db.close()


class ClientPortal:
    def __init__(self, root, user_id, connect_db, on_logout):
        self.root = root
        self.user_id = user_id
        self.connect_db = connect_db
        root.title("GymManager - panel klienta")
        root.geometry("920x700")
        root.minsize(860, 680)
        toolbar = ttk.Frame(root, padding=(22, 12))
        toolbar.pack(fill="x")
        ttk.Label(toolbar, text="GymManager · Panel klienta", font=("Segoe UI", 11, "bold")).pack(side="left")
        ttk.Button(toolbar, text="Wyloguj", command=on_logout).pack(side="right")
        ttk.Button(toolbar, text="Odśwież", command=self.refresh).pack(side="right", padx=10)
        page = tk.Frame(root, background="#f1f5f9", padx=22, pady=18)
        page.pack(fill="both", expand=True)
        self.greeting = tk.StringVar(master=root)
        self.notice = tk.StringVar(master=root)
        self.membership_notice = tk.StringVar(master=root)
        self.booking_notice = tk.StringVar(master=root)
        tk.Label(page, textvariable=self.greeting, font=("Segoe UI", 22, "bold"), background="#f1f5f9", foreground="#172b4d").pack(anchor="w")
        tk.Label(page, textvariable=self.notice, font=("Segoe UI", 10), background="#f1f5f9", foreground="#475569", wraplength=780, justify="left").pack(anchor="w", pady=(6, 14))
        self.membership_table = self.make_table(page, "Moje karnety", ("plan", "start", "end", "status"), ("Rodzaj", "Ważny od", "Data wygaśnięcia", "Status"), self.membership_notice)
        self.booking_table = self.make_table(page, "Moje zapisy na zajęcia", ("name", "trainer", "date", "time"), ("Zajęcia", "Trener", "Data", "Godzina"), self.booking_notice)
        self.refresh()

    def make_table(self, parent, title, columns, labels, notice):
        card = tk.Frame(parent, background="white", padx=16, pady=12, highlightbackground="#dce3ed", highlightthickness=1)
        card.pack(fill="both", expand=True, pady=(0, 12))
        tk.Label(card, text=title, font=("Segoe UI", 13, "bold"), background="white", foreground="#172b4d").pack(anchor="w", pady=(0, 10))
        frame = ttk.Frame(card)
        frame.pack(fill="both", expand=True)
        table = ttk.Treeview(frame, columns=columns, show="headings", height=4)
        for column, label in zip(columns, labels):
            table.heading(column, text=label)
            table.column(column, width=160, minwidth=100)
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=table.yview)
        scrollbar.pack(side="right", fill="y")
        table.configure(yscrollcommand=scrollbar.set)
        table.pack(fill="both", expand=True)
        tk.Label(card, textvariable=notice, background="white", foreground="#64748b", font=("Segoe UI", 9)).pack(anchor="w", pady=(6, 0))
        return table

    def refresh(self):
        for table in (self.membership_table, self.booking_table):
            for item in table.get_children():
                table.delete(item)
        self.greeting.set("Twój panel")
        self.notice.set("")
        self.membership_notice.set("")
        self.booking_notice.set("")
        try:
            name, memberships, bookings = get_client_data(self.connect_db, self.user_id)
        except sqlite3.Error:
            self.notice.set("Nie udało się odczytać danych. Spróbuj ponownie przyciskiem Odśwież.")
            return
        if name is None:
            self.notice.set("Twoje konto nie jest powiązane z klientem. Poproś administratora o przypisanie konta.")
            return
        self.greeting.set(f"Witaj, {name}")
        self.notice.set("Sprawdź ważność swoich karnetów i terminy zapisanych treningów.")
        for row in memberships:
            self.membership_table.insert("", "end", values=row)
        for row in bookings:
            self.booking_table.insert("", "end", values=row)
        self.membership_notice.set("Karnet jest aktywny również w dniu wygaśnięcia." if memberships else "Nie masz jeszcze przypisanego karnetu.")
        self.booking_notice.set(f"Liczba zapisów: {len(bookings)}" if bookings else "Nie masz jeszcze zapisów na zajęcia.")
