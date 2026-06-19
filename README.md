<div align="center">

# BudgetFlow

**Lokalna aplikacja webowa do zarządzania finansami osobistymi**

Projekt zaliczeniowy z przedmiotu **Projektowanie zaawansowanych systemów informatycznych**.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Flask](https://img.shields.io/badge/Flask-3.x-lightgrey)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57)
![Status](https://img.shields.io/badge/Status-Finished%20prototype-brightgreen)

</div>

## Opis projektu

**BudgetFlow** to prosta aplikacja webowa uruchamiana lokalnie w przeglądarce.  
System pozwala rejestrować przychody i wydatki, przypisywać transakcje do kategorii, filtrować dane, analizować miesięczne podsumowanie finansowe oraz eksportować transakcje do pliku CSV.

Aplikacja została przygotowana jako projekt edukacyjny. Nie wymaga zewnętrznego serwera bazy danych ani konfiguracji produkcyjnego środowiska.

## Status projektu

| Obszar | Informacja |
| --- | --- |
| Typ aplikacji | Lokalna aplikacja webowa |
| Backend | Python, Flask |
| Baza danych | SQLite |
| Frontend | HTML, CSS |
| Stan | Ukończony prototyp zaliczeniowy |
| Tryb działania | Lokalnie, przez `http://127.0.0.1:5000` |

## Funkcjonalności

- Dodawanie nowych transakcji finansowych.
- Edycja istniejących transakcji.
- Usuwanie wybranych transakcji.
- Oznaczanie transakcji jako przychód albo wydatek.
- Przypisywanie transakcji do kategorii.
- Zarządzanie kategoriami przychodów i wydatków.
- Filtrowanie transakcji według typu, kategorii, miesiąca oraz wyszukiwanej frazy.
- Dashboard z miesięcznym podsumowaniem finansowym.
- Raport wydatków według kategorii.
- Eksport danych do pliku CSV.
- Możliwość dodania przykładowych danych demonstracyjnych.

## Zrzuty ekranu

### Dashboard

![Dashboard aplikacji BudgetFlow](screenshots/screenshot_demo.png)

### Lista transakcji

![Lista transakcji](screenshots/screenshot_transakcje.png)

### Filtrowanie transakcji

![Filtrowanie transakcji](screenshots/screenshot_transakcje_filtr.png)

### Dodawanie transakcji

![Dodawanie transakcji](screenshots/screenshot_dodanie_transakcji.png)

### Kategorie

![Zarządzanie kategoriami](screenshots/screenshot_kategorie.png)

### Raporty

![Raporty finansowe](screenshots/screenshot_raporty.png)

## Technologie

| Technologia | Zastosowanie |
| --- | --- |
| Python | Logika aplikacji |
| Flask | Routing, obsługa formularzy i renderowanie widoków |
| SQLite | Lokalna baza danych |
| HTML | Struktura stron aplikacji |
| CSS | Wygląd interfejsu użytkownika |
| CSV | Eksport danych |

## Struktura projektu

```text
BudgetFlow/
├── app.py
├── requirements.txt
├── README.md
├── database/
│   └── schema.sql
├── screenshots/
│   ├── screenshot_demo.png
│   ├── screenshot_transakcje.png
│   ├── screenshot_transakcje_filtr.png
│   ├── screenshot_dodanie_transakcji.png
│   ├── screenshot_kategorie.png
│   └── screenshot_raporty.png
├── static/
│   └── style.css
└── templates/
    ├── base.html
    ├── dashboard.html
    ├── transactions.html
    ├── transaction_form.html
    ├── categories.html
    └── reports.html
```

## Instalacja i uruchomienie

### 1. Pobranie projektu

Po sklonowaniu repozytorium przejdź do folderu projektu:

```powershell
cd BudgetFlow
```

### 2. Utworzenie środowiska wirtualnego

```powershell
python -m venv .venv
```

### 3. Instalacja zależności

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 4. Uruchomienie aplikacji

```powershell
.\.venv\Scripts\python.exe app.py
```

### 5. Otwarcie aplikacji

Po uruchomieniu aplikacji otwórz w przeglądarce:

```text
http://127.0.0.1:5000
```

## Uwaga dotycząca PowerShell

Jeżeli PowerShell blokuje aktywację środowiska `.venv`, nie trzeba zmieniać polityki skryptów.  
Można uruchamiać komendy bezpośrednio przez interpreter ze środowiska wirtualnego:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

## Baza danych

Aplikacja korzysta z lokalnej bazy danych SQLite.  
Plik bazy danych tworzony jest automatycznie podczas pierwszego uruchomienia aplikacji w katalogu:

```text
instance/
```

Schemat bazy danych znajduje się w pliku:

```text
database/schema.sql
```

Główne tabele:

| Tabela | Opis |
| --- | --- |
| `categories` | Kategorie przychodów i wydatków |
| `transactions` | Transakcje finansowe użytkownika |

Relacja między tabelami:

```text
Jedna kategoria może posiadać wiele transakcji.
Jedna transakcja należy do jednej kategorii.
```

## Dane demonstracyjne

Aplikacja zawiera przycisk umożliwiający dodanie przykładowych danych demonstracyjnych.  
Pozwala to szybko sprawdzić działanie dashboardu, listy transakcji, filtrowania oraz raportów.

## Zakres projektu

Projekt jest lokalnym prototypem aplikacji zaliczeniowej.  
Nie zawiera systemu logowania, obsługi wielu użytkowników, zaawansowanych uprawnień ani konfiguracji wdrożenia produkcyjnego.

## Autor

**Eryk Zawłocki**

Projekt zaliczeniowy z przedmiotu **Projektowanie zaawansowanych systemów informatycznych**.
