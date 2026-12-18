import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox

from services import get_profile, save_profile, change_password
from ui_style import BACKGROUND, CARD, FONT, TEXT


def profile_dialog(root, connect_db, user_id):
    row = get_profile(connect_db, user_id)
    if row is None:
        return
    window = tk.Toplevel(root, background=BACKGROUND)
    window.title("Moje konto")
    window.transient(root)
    window.grab_set()
    card = tk.Frame(window, background=CARD, padx=24, pady=20)
    card.pack(fill="both", expand=True, padx=16, pady=16)
    tk.Label(card, text="Moje konto", font=(FONT, 18, "bold"), background=CARD, foreground=TEXT).pack(anchor="w", pady=(0, 12))
    fields = []
    for label, value in zip(("Imię i nazwisko", "E-mail", "Telefon"), row):
        tk.Label(card, text=label, background=CARD, foreground=TEXT).pack(anchor="w")
        entry = ttk.Entry(card, width=35, style="Schedule.TEntry")
        entry.insert(0, value or "")
        entry.pack(fill="x", pady=(3, 10))
        fields.append(entry)

    def save():
        try:
            save_profile(connect_db, user_id, *(entry.get() for entry in fields))
        except sqlite3.IntegrityError:
            messagebox.showerror("Błąd", "Ten e-mail jest już używany. Poproś administratora o powiązanie konta.", parent=window)
            return
        except (ValueError, sqlite3.Error) as error:
            messagebox.showerror("Błąd", str(error), parent=window)
            return
        messagebox.showinfo("Konto", "Dane zapisane.", parent=window)

    ttk.Button(card, text="Zapisz dane", command=save).pack(anchor="w", pady=(0, 14))
    passwords = []
    for label in ("Obecne hasło", "Nowe hasło"):
        tk.Label(card, text=label, background=CARD, foreground=TEXT).pack(anchor="w")
        entry = ttk.Entry(card, show="*", style="Schedule.TEntry")
        entry.pack(fill="x", pady=(3, 10))
        passwords.append(entry)

    def change():
        try:
            change_password(connect_db, user_id, passwords[0].get(), passwords[1].get())
        except (ValueError, sqlite3.Error) as error:
            messagebox.showerror("Błąd", str(error), parent=window)
            return
        for entry in passwords:
            entry.delete(0, "end")
        messagebox.showinfo("Konto", "Hasło zmienione.", parent=window)

    ttk.Button(card, text="Zmień hasło", command=change).pack(anchor="w")
    window.bind("<Escape>", lambda event: window.destroy())
