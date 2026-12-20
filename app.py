import sqlite3
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import ttk, messagebox

from admin_view import AdminView
from client_portal import ClientPortal
from customer_memberships import get_customers, add_customer, edit_customer, delete_customer, get_memberships, add_membership
from login_view import LoginView
from services import (
    accounts_exist,
    check_password,
    delete_record,
    get_account_choices,
    get_login_account,
    get_participants,
    get_schedule,
    initialize_database,
    link_customer,
    link_trainer,
    read_report,
    register_account,
    reserve_customer_class,
    store_class,
    store_trainer,
    validate_name,
)
from ui_style import ERROR, SUCCESS


DB = Path(__file__).with_name("gymmanager.db")


def connect_db():
    db = sqlite3.connect(DB)
    db.execute("PRAGMA foreign_keys = ON")
    return db


def create_tables():
    return initialize_database(connect_db)


def reserve_class(customer_id, class_id):
    return reserve_customer_class(connect_db, customer_id, class_id)


def has_users():
    return accounts_exist(connect_db)


def create_first_account(login, password):
    create_account(login, password, first_only=True)


def create_account(login, password, first_only=False, name=''):
    return register_account(connect_db, login, password, first_only, name)


def authenticate(login, password):
    return check_password(connect_db, login, password)


def get_report_data():
    return read_report(connect_db)


class GymManager(AdminView):
    def __init__(self, root, on_logout, user_id=None):
        super().__init__(root, on_logout, connect_db, user_id)
        self.refresh_all()

    def remove_selected(self, table, kind):
        selected = table.selection()
        if not selected:
            messagebox.showerror("Błąd", "Wybierz element z tabeli.")
            return
        record_id = int(table.item(selected[0], "values")[0])
        extra = " Usunięcie zajęć usunie też ich zapisy." if kind == "zajęcia" else ""
        if kind == "trener":
            extra = " Zajęcia pozostaną bez trenera."
        if not messagebox.askyesno("Potwierdzenie", f"Usunąć wybrany element ({kind})?{extra}"):
            return
        try:
            delete_record(connect_db, kind, record_id)
        except (ValueError, sqlite3.Error) as error:
            messagebox.showerror("Błąd", str(error))
            return
        if kind == "trener":
            self.clear_trainer_form()
        self.refresh_all()

    def delete_account(self):
        account = self.accounts.get(self.account_choice.get())
        if account is None:
            messagebox.showerror("Błąd", "Wybierz konto klienta.")
            return
        if messagebox.askyesno("Potwierdzenie", "Usunąć konto? Dane klienta pozostaną w bazie."):
            try:
                delete_record(connect_db, "konto", account[0])
                self.account_choice.set("")
                self.refresh_accounts()
                self.account_notice.set("Konto zostało usunięte.")
            except (ValueError, sqlite3.Error) as error:
                messagebox.showerror("Błąd", str(error))

    def on_tab_changed(self, event):
        if self.tabs.select() == str(self.report_tab):
            self.refresh_reports()
        elif self.tabs.select() == str(self.booking_tab):
            _, classes = get_schedule(connect_db)
            self.refresh_booking_choices(get_customers(), classes)
            self.refresh_participants()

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

    def refresh_accounts(self):
        accounts, customers = get_account_choices(connect_db)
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
        try:
            link_customer(connect_db, account[0], self.account_customers[self.account_customer.get()])
        except sqlite3.Error:
            self.account_notice.set("Nie udało się zapisać powiązania. Odśwież listy i spróbuj ponownie.")
            return
        self.refresh_accounts()
        self.account_notice.set("Powiązanie zostało zapisane.")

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

    def refresh_booking_choices(self, customers, classes):
        selected_class = getattr(self, "booking_classes", {}).get(self.booking_class.get())
        self.booking_customers = {f"{row[0]} - {row[1]} ({row[2]})": row[0] for row in customers}
        self.booking_customer_box["values"] = list(self.booking_customers)
        if self.booking_customer.get() not in self.booking_customers:
            self.booking_customer.set("")
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        self.booking_classes = {f"{row[0]} - {row[1]} | {row[3]} {row[4]} | wolne: {row[5] - row[6]}/{row[5]}": row[0] for row in classes if row[6] < row[5] and f"{row[3]} {row[4]}" > now}
        self.booking_class_box["values"] = list(self.booking_classes)
        previous = next((label for label, class_id in self.booking_classes.items() if class_id == selected_class), "")
        self.booking_class.set(previous or next(iter(self.booking_classes), ""))
        self.participant_classes = {f"{row[0]} - {row[1]} | {row[3]} {row[4]}": row[0] for row in classes}
        self.participant_class_box["values"] = ["Wszystkie zajęcia", *self.participant_classes]
        if self.participant_class.get() not in self.participant_classes:
            self.participant_class.set("Wszystkie zajęcia")
        if self.booking_classes:
            self.booking_notice.set("")
        elif any(f"{row[3]} {row[4]}" > now for row in classes):
            self.booking_notice.set("Wszystkie miejsca na nadchodzące zajęcia są zajęte.")
        else:
            self.booking_notice.set("Brak przyszłych terminów. Dodaj zajęcia z późniejszą datą lub godziną.")

    def refresh_participants(self, event=None):
        class_id = self.participant_classes.get(self.participant_class.get())
        rows = get_participants(connect_db, class_id)
        self.fill_table(self.booking_table, rows)
        for index, item in enumerate(self.booking_table.get_children()):
            self.booking_table.item(item, tags=("alternate",) if index % 2 else ())
        self.participant_count.set(f"Liczba zapisów: {len(rows)}" if rows else "Brak zapisanych uczestników.")

    def refresh_all(self):
        customers = get_customers()
        memberships = get_memberships()
        trainers, classes = get_schedule(connect_db)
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
        try:
            add_customer(name, email, phone)
            self.customer_name.set("")
            self.customer_email.set("")
            self.customer_phone.set("")
            self.refresh_all()
            self.customer_notice.set("Klient został dodany.")
        except ValueError as error:
            messagebox.showerror("Błąd", str(error))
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
        try:
            edit_customer(row[0], name, email, phone)
            self.refresh_all()
            self.customer_notice.set("Dane klienta zostały zapisane.")
        except ValueError as error:
            messagebox.showerror("Błąd", str(error))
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
            if not customer.isdigit():
                raise ValueError("Wybierz klienta.")
            add_membership(int(customer), self.membership_plan.get(), start, end)
            self.refresh_all()
            self.membership_notice.set("Karnet został dodany.")
        except ValueError as error:
            messagebox.showerror("Błąd", str(error))
        except sqlite3.IntegrityError:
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
        try:
            store_trainer(connect_db, trainer_id, name, specialty)
        except ValueError as error:
            messagebox.showerror("Błąd", str(error))
            return
        except sqlite3.Error:
            messagebox.showerror("Błąd", "Nie udało się zapisać danych trenera. Sprawdź dostęp do bazy.")
            return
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
        try:
            link_trainer(connect_db, trainer_id, class_id)
        except ValueError as error:
            messagebox.showerror("Błąd", str(error))
            return
        except sqlite3.Error:
            messagebox.showerror("Błąd", "Nie udało się przypisać trenera. Sprawdź dostęp do bazy.")
            return
        self.refresh_all()
        self.trainer_notice.set("Trener został przypisany do zajęć.")

    def add_class(self):
        self.class_notice.set("")
        try:
            name = self.class_name.get().strip()
            class_date = self.class_date.get().strip()
            class_time = self.class_time.get().strip()
            trainer_id = self.class_trainers.get(self.class_trainer.get())
            store_class(connect_db, name, class_date, class_time, self.class_capacity.get(), trainer_id)
        except ValueError as error:
            messagebox.showerror("Błąd", str(error))
            return
        except sqlite3.Error:
            messagebox.showerror("Błąd", "Nie udało się zapisać zajęć. Sprawdź dostęp do bazy i wybranego trenera.")
            return
        self.class_name.set("")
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


class LoginScreen(LoginView):
    def has_users(self):
        return has_users()

    def __init__(self, root):
        self.root = root
        self.show_login()

    def open_main(self, user):
        self.password.set("")
        self.clear_window()
        if user[1] == "admin":
            GymManager(self.root, self.show_login, user[0])
        else:
            ClientPortal(self.root, user[0], connect_db, self.show_login)

    def submit(self):
        self.notice_label.configure(foreground=ERROR)
        login = self.login.get().strip()
        password = self.password.get()
        if not login or not password.strip():
            self.notice.set("Podaj login i hasło.")
            return
        try:
            if self.registering:
                name = validate_name(self.full_name.get())
                self.selected_login_role = create_account(login, password, name=name)
                self.show_login(False)
                self.login.set(login)
                self.notice_label.configure(foreground=SUCCESS)
                self.notice.set("Konto utworzone. Zaloguj się.")
                return
            if not authenticate(login, password):
                self.password.set("")
                self.notice.set("Nieprawidłowy login lub hasło.")
                return
            account = get_login_account(connect_db, login)
            if account is None or account[1] != self.login_role.get():
                self.password.set("")
                self.notice.set("To konto ma inną rolę. Wybierz właściwy typ konta.")
                return
        except ValueError as error:
            self.notice.set(str(error))
            return
        except sqlite3.Error:
            self.notice.set("Nie udało się odczytać lub zapisać konta. Sprawdź dostęp do bazy.")
            return
        self.open_main(account)


def main():
    create_tables()
    root = tk.Tk()
    LoginScreen(root)
    root.mainloop()


if __name__ == "__main__":
    main()
