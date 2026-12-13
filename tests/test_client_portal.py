import sqlite3
import sys
import tempfile
import tkinter as tk
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import app
import customer_memberships
from client_portal import ClientPortal, get_client_data


class ClientPortalTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.original_db = app.DB
        self.original_customers_db = customer_memberships.DB
        app.DB = Path(self.directory.name) / "test.db"
        customer_memberships.DB = app.DB
        app.create_tables()
        app.create_account("admin", "hasło administratora")
        app.create_account("anna", "hasło Anny")
        app.create_account("jan", "hasło Jana")
        db = app.connect_db()
        try:
            db.executescript("""
                INSERT INTO customers (id, name, email, phone) VALUES
                    (1, 'Anna', 'anna@example.com', '111111111'),
                    (2, 'Jan', 'jan@example.com', '222222222');
                UPDATE users SET customer_id = 1 WHERE login = 'anna';
                UPDATE users SET customer_id = 2 WHERE login = 'jan';
                INSERT INTO memberships (customer_id, plan, start_date, end_date) VALUES
                    (1, 'Aktywny Anny', date('now', '-10 days'), date('now')),
                    (1, 'Wygasły Anny', date('now', '-20 days'), date('now', '-1 day')),
                    (1, 'Przyszły Anny', date('now', '+1 day'), date('now', '+30 days')),
                    (2, 'Prywatny Jana', date('now'), date('now', '+50 days'));
                INSERT INTO trainers (id, name) VALUES (1, 'Trener');
                INSERT INTO classes (id, name, trainer_id, class_date, class_time, capacity) VALUES
                    (1, 'Joga', 1, date('now', '+1 day'), '10:00', 10),
                    (2, 'Boks', 1, date('now', '+2 days'), '11:00', 10);
                INSERT INTO bookings (customer_id, class_id) VALUES (1, 1), (2, 2);
            """)
            self.anna_id = db.execute("SELECT id FROM users WHERE login = 'anna'").fetchone()[0]
            self.jan_id = db.execute("SELECT id FROM users WHERE login = 'jan'").fetchone()[0]
        finally:
            db.close()
        self.root = tk.Tk()
        self.root.withdraw()

    def tearDown(self):
        self.root.destroy()
        app.DB = self.original_db
        customer_memberships.DB = self.original_customers_db
        self.directory.cleanup()

    def test_client_reads_only_own_memberships_and_bookings(self):
        name, memberships, bookings = get_client_data(app.connect_db, self.anna_id)
        self.assertEqual(name, "Anna")
        self.assertEqual({row[0]: row[3] for row in memberships}, {"Aktywny Anny": "Aktywny", "Wygasły Anny": "Wygasły", "Przyszły Anny": "Zaplanowany"})
        self.assertEqual([row[0] for row in bookings], ["Joga"])
        self.assertNotIn("Jan", repr((name, memberships, bookings)))
        self.assertNotIn("111111111", repr((name, memberships, bookings)))

    def test_panel_shows_expiry_and_refreshes_database_changes(self):
        portal = ClientPortal(self.root, self.anna_id, app.connect_db, lambda: None)
        rows = [portal.membership_table.item(item, "values") for item in portal.membership_table.get_children()]
        with app.connect_db() as db:
            today = db.execute("SELECT date('now')").fetchone()[0]
            db.execute("DELETE FROM bookings WHERE customer_id = 1")
            db.execute("INSERT INTO bookings (customer_id, class_id) VALUES (1, 2)")
        self.assertTrue(any(row[0] == "Aktywny Anny" and row[2:] == (today, "Aktywny") for row in rows))
        portal.refresh()
        self.assertEqual([portal.booking_table.item(item, "values")[0] for item in portal.booking_table.get_children()], ["Boks"])

    def test_unlinked_and_deleted_customer_clear_private_data(self):
        portal = ClientPortal(self.root, self.anna_id, app.connect_db, lambda: None)
        self.assertTrue(portal.membership_table.get_children())
        with app.connect_db() as db:
            db.execute("DELETE FROM customers WHERE id = 1")
        portal.refresh()
        self.assertFalse(portal.membership_table.get_children())
        self.assertFalse(portal.booking_table.get_children())
        self.assertIn("nie jest powiązane", portal.notice.get())
        self.assertEqual(get_client_data(app.connect_db, self.jan_id)[0], "Jan")

    def test_missing_account_has_no_access(self):
        self.assertEqual(get_client_data(app.connect_db, -1), (None, [], []))
        app.create_account("nowy", "nowe hasło")
        with app.connect_db() as db:
            user_id = db.execute("SELECT id FROM users WHERE login = 'nowy'").fetchone()[0]
        self.assertEqual(get_client_data(app.connect_db, user_id), (None, [], []))

    def test_login_and_account_switch_keep_clients_separate(self):
        screen = app.LoginScreen(self.root)
        for login, password, expected, other in (("anna", "hasło Anny", "Joga", "Boks"), ("jan", "hasło Jana", "Boks", "Joga")):
            screen.login.set(login)
            screen.password.set(password)
            screen.submit()
            self.assertEqual(self.root.title(), "GymManager - panel klienta")
            widgets = list(self.root.winfo_children())
            tables = []
            logout = None
            while widgets:
                widget = widgets.pop()
                if isinstance(widget, app.ttk.Notebook):
                    self.fail("Klient otrzymał dostęp do zakładek administratora")
                if isinstance(widget, app.ttk.Treeview):
                    tables.append(widget)
                if isinstance(widget, app.ttk.Button) and widget.cget("text") == "Wyloguj":
                    logout = widget
                widgets.extend(widget.winfo_children())
            values = repr([table.item(item, "values") for table in tables for item in table.get_children()])
            self.assertIn(expected, values)
            self.assertNotIn(other, values)
            self.assertIsNotNone(logout)
            logout.invoke()

    def test_admin_can_link_account_and_changes_persist(self):
        manager = app.GymManager(self.root, lambda: None)
        label = next(label for label, account in manager.accounts.items() if account[0] == self.anna_id)
        manager.account_choice.set(label)
        manager.account_customer.set("2 - Jan")
        manager.save_account_customer()
        app.create_tables()
        self.assertEqual(get_client_data(app.connect_db, self.anna_id)[0], "Jan")
        self.assertEqual([row[0] for row in get_client_data(app.connect_db, self.anna_id)[2]], ["Boks"])

    def test_old_users_database_migrates_without_losing_passwords(self):
        with app.connect_db() as db:
            db.execute("DROP TABLE users")
            db.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, login TEXT UNIQUE, password_salt BLOB, password_hash BLOB)")
        app.create_tables()
        app.create_account("pierwszy", "hasło")
        app.create_account("drugi", "hasło")
        with app.connect_db() as db:
            db.execute("ALTER TABLE users RENAME TO new_users")
            db.execute("CREATE TABLE users AS SELECT id, login, password_salt, password_hash FROM new_users")
            db.execute("DROP TABLE new_users")
        app.create_tables()
        app.create_tables()
        self.assertTrue(app.authenticate("pierwszy", "hasło"))
        with app.connect_db() as db:
            self.assertEqual(db.execute("SELECT login, role, customer_id FROM users ORDER BY id").fetchall(), [("pierwszy", "admin", None), ("drugi", "client", None)])


if __name__ == "__main__":
    unittest.main()
