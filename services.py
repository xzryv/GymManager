import hashlib
import hmac
import re
import secrets
import sqlite3
from datetime import date, datetime, time


def validate_name(name):
    parts = name.split()
    if len(parts) < 2:
        raise ValueError("Podaj imię i nazwisko.")
    for part in parts:
        if not all(word.isalpha() for word in re.split("[-'’]", part)):
            raise ValueError("Imię i nazwisko mogą zawierać litery, łącznik i apostrof.")
    return " ".join(parts)


def validate_contact(name, email, phone):
    name = validate_name(name)
    email = email.strip()
    phone = phone.strip()
    local, _, domain = email.partition("@")
    label = r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?"
    valid_domain = re.fullmatch(rf"(?:{label}\.)+[a-zA-Z]{{2,63}}", domain)
    valid_local = re.fullmatch(r"[a-zA-Z0-9_+%'-]+(?:\.[a-zA-Z0-9_+%'-]+)*", local)
    if not valid_local or not valid_domain or len(local) > 64 or len(email) > 254:
        raise ValueError("Podaj poprawny adres e-mail.")
    if phone and not re.fullmatch(r"\+?[0-9]+(?:[ -][0-9]+)*", phone):
        raise ValueError("Podaj poprawny numer telefonu.")
    if phone and not 9 <= len(re.sub(r"\D", "", phone)) <= 15:
        raise ValueError("Telefon powinien mieć od 9 do 15 cyfr.")
    return name, email, phone


def delete_record(connect_db, kind, record_id):
    queries = {
        "trener": "DELETE FROM trainers WHERE id = ?",
        "zajęcia": "DELETE FROM classes WHERE id = ?",
        "karnet": "DELETE FROM memberships WHERE id = ?",
        "zapis": "DELETE FROM bookings WHERE id = ?",
        "konto": "DELETE FROM users WHERE id = ? AND role = 'client'"
    }
    db = connect_db()
    try:
        if not db.execute(queries[kind], (record_id,)).rowcount:
            raise ValueError("Wybrany element już nie istnieje.")
        db.commit()
    finally:
        db.close()


def get_profile(connect_db, user_id):
    db = connect_db()
    try:
        return db.execute("SELECT COALESCE(customers.name, users.display_name), COALESCE(customers.email, users.email), COALESCE(customers.phone, users.phone) FROM users LEFT JOIN customers ON customers.id = users.customer_id WHERE users.id = ?", (user_id,)).fetchone()
    finally:
        db.close()


def save_profile(connect_db, user_id, name, email, phone):
    name, email, phone = validate_contact(name, email, phone)
    db = connect_db()
    try:
        db.execute("BEGIN IMMEDIATE")
        user = db.execute("SELECT customer_id, role FROM users WHERE id = ?", (user_id,)).fetchone()
        if user is None:
            raise ValueError("Konto nie istnieje.")
        db.execute("UPDATE users SET display_name = ?, email = ?, phone = ? WHERE id = ?", (name, email, phone, user_id))
        if user[0] is not None:
            db.execute("UPDATE customers SET name = ?, email = ?, phone = ? WHERE id = ?", (name, email, phone, user[0]))
        elif user[1] == "client":
            customer = db.execute("INSERT INTO customers (name, email, phone) VALUES (?, ?, ?)", (name, email, phone))
            db.execute("UPDATE users SET customer_id = ? WHERE id = ?", (customer.lastrowid, user_id))
        db.commit()
    finally:
        db.close()


def change_password(connect_db, user_id, old, new):
    if len(new) < 8 or not new.strip():
        raise ValueError("Nowe hasło musi mieć co najmniej 8 znaków.")
    db = connect_db()
    try:
        row = db.execute("SELECT password_salt, password_hash FROM users WHERE id = ?", (user_id,)).fetchone()
        if row is None or not hmac.compare_digest(hashlib.pbkdf2_hmac("sha256", old.encode(), row[0], 600000), row[1]):
            raise ValueError("Obecne hasło jest nieprawidłowe.")
        salt = secrets.token_bytes(16)
        digest = hashlib.pbkdf2_hmac("sha256", new.encode(), salt, 600000)
        db.execute("UPDATE users SET password_salt = ?, password_hash = ? WHERE id = ?", (salt, digest, user_id))
        db.commit()
    finally:
        db.close()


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


def store_trainer(connect_db, trainer_id, name, specialty):
    name = validate_name(name)
    db = connect_db()
    try:
        if trainer_id is None:
            db.execute("INSERT INTO trainers (name, specialty) VALUES (?, ?)", (name, specialty))
        else:
            result = db.execute("UPDATE trainers SET name = ?, specialty = ? WHERE id = ?", (name, specialty, trainer_id))
            if result.rowcount == 0:
                raise ValueError("Wybrany trener już nie istnieje. Odśwież listę.")
        db.commit()
    finally:
        db.close()


def link_trainer(connect_db, trainer_id, class_id):
    db = connect_db()
    try:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT id FROM trainers WHERE id = ?", (trainer_id,)).fetchone() is None:
            raise ValueError("Wybrany trener już nie istnieje. Odśwież listę.")
        result = db.execute("UPDATE classes SET trainer_id = ? WHERE id = ?", (trainer_id, class_id))
        if result.rowcount == 0:
            raise ValueError("Wybrane zajęcia już nie istnieją. Odśwież listę.")
        db.commit()
    finally:
        db.close()


def store_class(connect_db, name, class_date, class_time, capacity_value, trainer_id):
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
    if datetime.combine(parsed_date, parsed_time) <= datetime.now():
        raise ValueError("Ten termin już minął. Wybierz przyszłą datę i godzinę.")
    try:
        capacity = int(capacity_value)
        if not 1 <= capacity <= 9223372036854775807:
            raise ValueError
    except ValueError:
        raise ValueError("Limit miejsc musi być liczbą całkowitą większą od zera.")
    db = connect_db()
    try:
        if trainer_id is None or db.execute("SELECT id FROM trainers WHERE id = ?", (trainer_id,)).fetchone() is None:
            raise ValueError("Wybierz istniejącego trenera z listy.")
        db.execute("INSERT INTO classes (name, trainer_id, class_date, class_time, capacity) VALUES (?, ?, ?, ?, ?)", (name, trainer_id, class_date, class_time, capacity))
        db.commit()
    finally:
        db.close()


def get_account_choices(connect_db):
    db = connect_db()
    try:
        accounts = db.execute("SELECT id, login, customer_id FROM users WHERE role = 'client' ORDER BY login").fetchall()
        customers = db.execute("SELECT id, name FROM customers ORDER BY name").fetchall()
    finally:
        db.close()
    return accounts, customers


def get_participants(connect_db, class_id):
    db = connect_db()
    try:
        rows = db.execute("SELECT bookings.id, customers.name, classes.name, classes.class_date, classes.class_time FROM bookings JOIN customers ON customers.id = bookings.customer_id JOIN classes ON classes.id = bookings.class_id WHERE (? IS NULL OR classes.id = ?) ORDER BY classes.class_date, classes.class_time, customers.name, bookings.id", (class_id, class_id)).fetchall()
    finally:
        db.close()
    return rows


def get_schedule(connect_db):
    db = connect_db()
    try:
        trainers = db.execute("SELECT id, name, specialty FROM trainers ORDER BY name").fetchall()
        classes = db.execute("SELECT classes.id, classes.name, COALESCE(trainers.name, ''), classes.class_date, classes.class_time, classes.capacity, COUNT(bookings.id) FROM classes LEFT JOIN trainers ON trainers.id = classes.trainer_id LEFT JOIN bookings ON bookings.class_id = classes.id GROUP BY classes.id ORDER BY classes.class_date, classes.class_time").fetchall()
        return trainers, classes
    finally:
        db.close()


def link_customer(connect_db, user_id, customer_id):
    db = connect_db()
    try:
        db.execute("UPDATE users SET customer_id = ? WHERE id = ? AND role = 'client'", (customer_id, user_id))
        db.commit()
    finally:
        db.close()


def get_login_account(connect_db, login):
    db = connect_db()
    try:
        return db.execute("SELECT id, role FROM users WHERE login = ?", (login,)).fetchone()
    finally:
        db.close()


def initialize_database(connect_db):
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
    for column in ("display_name", "email", "phone"):
        if column not in columns:
            db.execute(f"ALTER TABLE users ADD COLUMN {column} TEXT")
    db.commit()
    db.close()


def reserve_customer_class(connect_db, customer_id, class_id):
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


def accounts_exist(connect_db):
    db = connect_db()
    try:
        return db.execute("SELECT 1 FROM users LIMIT 1").fetchone() is not None
    finally:
        db.close()


def register_account(connect_db, login, password, first_only=False, name=''):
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
        db.execute("INSERT INTO users (login, password_salt, password_hash, role, display_name) VALUES (?, ?, ?, ?, ?)", (login, salt, password_hash, role, name))
        db.commit()
        return role
    except sqlite3.IntegrityError:
        raise ValueError("Ten login jest już zajęty. Wybierz inny.") from None
    finally:
        db.close()


def check_password(connect_db, login, password):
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


def read_report(connect_db):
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
