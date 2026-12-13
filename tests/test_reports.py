import sqlite3
import sys
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import app
import customer_memberships


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.original_db = app.DB
        self.original_customers_db = customer_memberships.DB
        app.DB = Path(self.directory.name) / "reports.db"
        customer_memberships.DB = app.DB
        app.create_tables()
        self.root = tk.Tk()
        self.root.withdraw()

    def tearDown(self):
        self.root.destroy()
        app.DB = self.original_db
        customer_memberships.DB = self.original_customers_db
        self.directory.cleanup()

    def seed_data(self):
        with app.connect_db() as db:
            db.executescript("""
                INSERT INTO customers (id, name, email) VALUES
                    (1, 'Anna', 'anna@example.com'),
                    (2, 'Jan', 'jan@example.com'),
                    (3, 'Ewa', 'ewa@example.com');
                INSERT INTO memberships (customer_id, plan, start_date, end_date) VALUES
                    (1, 'Na dziś', date('now'), date('now')),
                    (1, 'Miesięczny', date('now', '-10 days'), date('now', '+20 days')),
                    (2, 'Wygasły', date('now', '-30 days'), date('now', '-1 day')),
                    (3, 'Zaplanowany', date('now', '+1 day'), date('now', '+31 days'));
            """)

    def assert_counts(self, manager, counts):
        self.assertEqual((manager.report_customers.get(), manager.report_active.get(), manager.report_expired.get()), tuple(map(str, counts)))

    def test_empty_database_shows_zeros(self):
        self.assertEqual(app.get_report_data()[:3], (0, 0, 0))
        manager = app.GymManager(self.root, lambda: None)
        self.assert_counts(manager, (0, 0, 0))
        self.assertIn("Ostatnia aktualizacja:", manager.report_updated.get())

    def test_counts_customers_and_membership_date_boundaries(self):
        self.seed_data()
        self.assertEqual(app.get_report_data()[:3], (3, 2, 1))
        memberships = customer_memberships.get_memberships()
        self.assertEqual(sum(row[-1] == "Aktywny" for row in memberships), 2)
        self.assertEqual(sum(row[-1] == "Wygasły" for row in memberships), 1)

    def test_tab_open_and_refresh_button_read_current_database(self):
        manager = app.GymManager(self.root, lambda: None)
        self.root.update()
        self.seed_data()
        manager.tabs.select(manager.report_tab)
        self.root.update()
        self.assert_counts(manager, (3, 2, 1))
        with app.connect_db() as db:
            db.execute("UPDATE memberships SET end_date = date('now', '-1 day'), start_date = date('now', '-30 days') WHERE plan = 'Na dziś'")
        actions = next(widget for widget in manager.report_tab.winfo_children() if isinstance(widget, tk.Frame) and any(isinstance(child, app.ttk.Button) for child in widget.winfo_children()))
        next(widget for widget in actions.winfo_children() if isinstance(widget, app.ttk.Button)).invoke()
        self.assert_counts(manager, (3, 1, 2))

    def test_customer_changes_update_report_and_cascade_memberships(self):
        self.seed_data()
        manager = app.GymManager(self.root, lambda: None)
        manager.customer_name.set("Nowy klient")
        manager.customer_email.set("nowy@example.com")
        manager.add_customer()
        self.assert_counts(manager, (4, 2, 1))
        customer_memberships.delete_customer(1)
        manager.refresh_all()
        self.assert_counts(manager, (3, 0, 1))

    def test_read_failure_hides_stale_counts_and_allows_retry(self):
        self.seed_data()
        manager = app.GymManager(self.root, lambda: None)
        with patch.object(app, "get_report_data", side_effect=sqlite3.OperationalError("unavailable")):
            manager.refresh_reports()
        self.assertEqual(manager.report_customers.get(), "—")
        self.assertEqual(manager.report_active.get(), "—")
        self.assertEqual(manager.report_expired.get(), "—")
        self.assertTrue(manager.report_notice.get())
        self.assertEqual(manager.report_updated.get(), "")
        manager.refresh_reports()
        self.assert_counts(manager, (3, 2, 1))
        self.assertEqual(manager.report_notice.get(), "")


if __name__ == "__main__":
    unittest.main()
