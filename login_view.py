import tkinter as tk

from ui_style import (
    FONT, MUTED, BACKGROUND, HEADER, ACCENT, TEXT, BORDER, HEADER_MUTED, HEADER_HOVER, BODY,
    PALE, ACCENT_HOVER, LABEL, ERROR, BORDER_DARK, FOCUS,
)


class LoginView:
    def clear_window(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def show_login(self, register=None):
        self.clear_window()
        self.first_account = not self.has_users()
        self.registering = self.first_account if register is None else register
        self.root.title("GymManager - logowanie")
        self.root.geometry("920x700")
        self.root.minsize(860, 700)
        page = tk.Frame(self.root, background=BACKGROUND)
        page.pack(fill="both", expand=True)
        sidebar = tk.Frame(page, background=HEADER, width=300, padx=32, pady=36)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        logo = tk.Canvas(sidebar, width=48, height=48, background=ACCENT, highlightthickness=0)
        logo.pack(anchor="w", pady=(0, 18))
        logo.create_line(13, 24, 35, 24, fill="white", width=4)
        for x, top, bottom in ((12, 17, 31), (17, 13, 35), (31, 13, 35), (36, 17, 31)):
            logo.create_line(x, top, x, bottom, fill="white", width=4)
        tk.Label(sidebar, text="GymManager", font=(FONT, 24, "bold"), background=HEADER, foreground="white").pack(anchor="w")
        tk.Label(sidebar, text="Twoja siłownia. Jeden system.", font=(FONT, 10), background=HEADER, foreground=HEADER_MUTED).pack(anchor="w", pady=(8, 40))
        tk.Frame(sidebar, background=HEADER_HOVER, height=2, width=40).pack(anchor="w", pady=(0, 24))
        tk.Label(sidebar, text="Więcej czasu\nna dobry trening.", font=(FONT, 21, "bold"), justify="left", background=HEADER, foreground="white").pack(anchor="w")
        tk.Label(sidebar, text="Klienci, karnety i zajęcia\nzawsze pod ręką.", font=(FONT, 11), justify="left", background=HEADER, foreground=HEADER_MUTED).pack(anchor="w", pady=(14, 0))
        tk.Label(sidebar, text="SYSTEM ZARZĄDZANIA SIŁOWNIĄ", font=(FONT, 8, "bold"), background=HEADER, foreground=HEADER_MUTED).pack(side="bottom", anchor="w")
        content = tk.Frame(page, background=BACKGROUND, padx=36, pady=20)
        content.pack(side="left", fill="both", expand=True)
        card = tk.Frame(content, background="white", highlightbackground=BORDER, highlightthickness=1, padx=30, pady=22)
        card.pack(fill="x", expand=True)
        choices = tk.Frame(card, background="white")
        choices.pack(fill="x", pady=(0, 20))
        for column, (text, register) in enumerate((("Zaloguj się", False), ("Zarejestruj się", True))):
            selected = self.registering == register
            tk.Button(choices, text=text, command=lambda mode=register: self.show_login(mode), font=(FONT, 10, "bold"), background=ACCENT if selected else PALE, foreground="white" if selected else ACCENT, activebackground=ACCENT_HOVER, activeforeground="white", relief="flat", borderwidth=0, pady=10, cursor="hand2").grid(row=0, column=column, sticky="ew", padx=(0, 4) if column == 0 else (4, 0))
            choices.columnconfigure(column, weight=1, uniform="login_choices")
        if not self.registering:
            self.login_role = tk.StringVar(master=self.root, value=getattr(self, "selected_login_role", "admin"))
            role_choices = tk.Frame(card, background="white")
            role_choices.pack(fill="x", pady=(0, 16))
            for role, label in (("admin", "Administrator"), ("client", "Użytkownik")):
                tk.Radiobutton(role_choices, text=label, value=role, variable=self.login_role, command=lambda value=role: setattr(self, "selected_login_role", value), font=(FONT, 10, "bold"), background="white", foreground=ACCENT, activebackground="white", selectcolor="white", padx=12, pady=8, cursor="hand2").pack(side="left", padx=(0, 8))
        badge = "REJESTRACJA KONTA" if self.registering else "LOGOWANIE"
        tk.Label(card, text=badge, font=(FONT, 9, "bold"), foreground=ACCENT, background="white").pack(anchor="w", pady=(0, 12))
        title = ("Utwórz pierwsze konto" if self.first_account else "Utwórz konto") if self.registering else "Witaj ponownie"
        tk.Label(card, text=title, font=(FONT, 23, "bold"), foreground=TEXT, background="white").pack(anchor="w")
        subtitle = "Ustal dane, których użyjesz do logowania." if self.registering else "Zaloguj się, aby otworzyć swój panel."
        tk.Label(card, text=subtitle, font=(FONT, 10), foreground=MUTED, background="white", wraplength=370, justify="left").pack(anchor="w", pady=(6, 16))
        self.login = tk.StringVar(master=self.root)
        self.password = tk.StringVar(master=self.root)
        self.notice = tk.StringVar(master=self.root)
        self.full_name = tk.StringVar(master=self.root)
        if self.registering:
            self.make_login_field(card, "Imię i nazwisko", self.full_name)
        login_entry = self.make_login_field(card, "Login", self.login)
        self.password_entry = self.make_login_field(card, "Hasło", self.password, show="*")
        self.show_password = tk.BooleanVar(master=self.root, value=False)
        tk.Checkbutton(card, text="Pokaż hasło", variable=self.show_password, command=self.toggle_password, font=(FONT, 10), background="white", foreground=BODY, activebackground="white", activeforeground=TEXT, selectcolor="white", cursor="hand2", padx=0, highlightthickness=0, borderwidth=0).pack(anchor="w", pady=(0, 16))
        action = "Utwórz konto" if self.registering else "Zaloguj się"
        button = tk.Button(card, text=action, command=self.submit, font=(FONT, 11, "bold"), background=ACCENT, foreground="white", activebackground=ACCENT_HOVER, activeforeground="white", relief="flat", borderwidth=0, pady=12, cursor="hand2", highlightthickness=2, highlightbackground="white", highlightcolor=FOCUS)
        button.pack(fill="x")
        button.bind("<Enter>", lambda event: button.configure(background=ACCENT_HOVER))
        button.bind("<Leave>", lambda event: button.configure(background=ACCENT))
        self.notice_label = tk.Label(card, textvariable=self.notice, foreground=ERROR, background="white", font=(FONT, 10), wraplength=360, justify="left", anchor="w", height=2)
        self.notice_label.pack(fill="x", pady=(10, 0))
        tk.Label(content, text="Pierwsze konto jest kontem administratora.\nKolejne konta otrzymują dostęp do panelu klienta.", font=(FONT, 9), background=BACKGROUND, foreground=MUTED, justify="center").pack(pady=(16, 0))
        login_entry.bind("<Return>", lambda event: self.submit())
        self.password_entry.bind("<Return>", lambda event: self.submit())
        login_entry.focus_set()

    def make_login_field(self, parent, label, value, show=""):
        tk.Label(parent, text=label, font=(FONT, 10, "bold"), background="white", foreground=LABEL).pack(anchor="w", pady=(0, 6))
        frame = tk.Frame(parent, background="white", highlightbackground=BORDER_DARK, highlightcolor=ACCENT, highlightthickness=1)
        frame.pack(fill="x", pady=(0, 16))
        entry = tk.Entry(frame, textvariable=value, show=show, font=(FONT, 12), background="white", foreground=TEXT, insertbackground=TEXT, relief="flat", borderwidth=0, width=20)
        entry.pack(fill="x", padx=12, pady=10)
        entry.bind("<FocusIn>", lambda event: frame.configure(highlightbackground=ACCENT))
        entry.bind("<FocusOut>", lambda event: frame.configure(highlightbackground=BORDER_DARK))
        return entry

    def toggle_password(self):
        self.password_entry.configure(show="" if self.show_password.get() else "*")
