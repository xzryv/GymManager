import sqlite3

from client_view import ClientView
from services import book_client_class, cancel_client_booking, get_available_classes, get_client_data


class ClientPortal(ClientView):
    def __init__(self, root, user_id, connect_db, on_logout):
        super().__init__(root, user_id, connect_db, on_logout)
        self.refresh()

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
        self.refresh()
        self.booking_notice.set("Zapisano na zajęcia.")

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
        self.refresh()
        self.booking_notice.set("Zapis został anulowany.")

    def refresh(self):
        for table in (self.membership_table, self.booking_table, self.available_table):
            for item in table.get_children():
                table.delete(item)
        self.book_button.configure(state="disabled")
        self.available_notice.set("")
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
        for row in available:
            self.available_table.insert("", "end", values=row)
        if available:
            self.available_notice.set(f"Terminy z wolnymi miejscami: {len(available)}")
        else:
            self.available_notice.set("Brak nadchodzących zajęć z wolnymi miejscami.")
        if name is None:
            self.notice.set("Twoje konto nie jest powiązane z klientem. Poproś administratora o przypisanie konta.")
            return
        if available:
            self.book_button.configure(state="normal")
        self.greeting.set(f"Witaj, {name}")
        self.notice.set("Sprawdź karnety, zapisy i wolne miejsca na zajęciach.")
        for row in memberships:
            self.membership_table.insert("", "end", values=row)
        for row in bookings:
            self.booking_table.insert("", "end", values=row)
        self.membership_notice.set("Karnet jest aktywny również w dniu wygaśnięcia." if memberships else "Nie masz jeszcze przypisanego karnetu.")
        self.booking_notice.set(f"Liczba zapisów: {len(bookings)}" if bookings else "Nie masz jeszcze zapisów na zajęcia.")
