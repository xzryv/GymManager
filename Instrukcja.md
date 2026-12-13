# Instrukcja GymManager

## Uruchomienie programu

1. Zainstaluj Python 3.
2. Otwórz terminal w folderze projektu.
3. Uruchom `python app.py`.
4. Wybierz **Zaloguj się** lub **Zarejestruj się**. Jeśli nie masz konta, zarejestruj login i hasło, a następnie się zaloguj.
5. Pierwsze konto ma uprawnienia administratora. Kolejne konta otwierają panel klienta. Administrator również musi się zalogować.

Program zapisuje dane w pliku `gymmanager.db` w folderze projektu. Zachowaj ten plik, aby nie stracić danych.

## Logowanie i wylogowanie

Przy logowaniu i rejestracji login oraz hasło są wymagane. Przy pustych polach lub niepoprawnych danych program wyświetla komunikat i pozostaje na formularzu. Rejestracja umożliwia dodawanie kolejnych kont; każdy login musi być unikalny.

Przycisk **Wyloguj** zamyka widok główny i wraca do logowania. Konto pozostaje dostępne po ponownym uruchomieniu programu. Hasło jest zapisywane jako skrót PBKDF2-SHA256 z losową solą, a nie jako zwykły tekst.

## Panel klienta — US-7

Po zalogowaniu kontem klienta dostępne są:

- **Moje karnety:** rodzaj karnetu, początek ważności, data wygaśnięcia i status: aktywny, wygasły lub zaplanowany.
- **Moje zapisy na zajęcia:** nazwa treningu, trener, data i godzina.
- **Odśwież:** ponowne pobranie danych z bazy.

Klient widzi wyłącznie dane powiązane ze swoim kontem. Nie wybiera identyfikatora klienta i nie ma dostępu do zakładek administracyjnych. Jeśli nie ma przypisanego karnetu lub zapisów, panel pokazuje stosowny komunikat.

Administrator przypisuje konta w zakładce **Konta klientów**:

1. Dodaj klienta w zakładce **Klienci** i poproś go o zarejestrowanie konta.
2. W zakładce **Konta klientów** wybierz **Odśwież konta**.
3. Wybierz właściwe konto oraz klienta, a następnie **Zapisz powiązanie**.
4. Klient może się zalogować i zobaczyć swoje dane. Jeśli jest już zalogowany, wybiera **Odśwież**.

Konto bez przypisania pokazuje prośbę o kontakt z administratorem i nie udostępnia danych innych osób. Przy aktualizacji starszej bazy najstarsze konto otrzymuje rolę administratora, a pozostałe rolę klienta. Dotychczasowe hasła i dane zostają zachowane.

## Raporty administratora — US-08

Po zalogowaniu kontem administratora otwórz zakładkę **Raporty**. Zawiera ona liczbę wszystkich zarejestrowanych klientów, aktywnych karnetów i wygasłych karnetów. Liczba klientów dotyczy rekordów w zakładce **Klienci**, niezależnie od posiadania konta do logowania.

Karnet jest aktywny od daty rozpoczęcia do daty wygaśnięcia włącznie. Wygasły karnet ma datę końca wcześniejszą niż dzisiaj. Karnety zaplanowane na przyszłość nie są zaliczane do tych dwóch grup.

Raport pobiera dane przy otwarciu zakładki, po zmianach klientów i karnetów oraz po wybraniu **Odśwież raport**. Obok przycisku widoczny jest czas ostatniej aktualizacji. Raporty nie są dostępne w panelu klienta.

## Zarządzanie siłownią

Poniższe zakładki są dostępne po zalogowaniu kontem administratora.

- **Klienci:** wpisz dane i wybierz Dodaj. Aby zmienić dane, zaznacz klienta w tabeli, popraw pola i wybierz Zapisz edycję. Zaznaczonego klienta można usunąć przyciskiem Usuń.
- **Karnety:** wybierz klienta, rodzaj karnetu i wpisz daty w formacie RRRR-MM-DD.
- **Trenerzy:** dodaj imię i nazwisko oraz specjalizację. ID trenera będzie widoczne w tabeli.
- **Zajęcia:** wpisz nazwę, opcjonalne ID trenera, datę, godzinę i limit miejsc.
- **Zapisy:** wpisz ID klienta i ID zajęć. ID można sprawdzić w tabelach Klienci i Zajęcia.

Daty wpisuj w formacie `2026-10-30`.
