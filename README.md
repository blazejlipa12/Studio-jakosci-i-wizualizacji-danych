# Studio jakości danych – Laboratorium 6

## Cel
Program w Pythonie wykorzystujący Pandas do wczytywania plików CSV, profilowania,
wykrywania problemów jakości danych oraz wykonywania kontrolowanych operacji
czyszczenia. Program przechowuje kopię danych surowych, dzięki czemu można
przywrócić stan początkowy bez ponownego uruchamiania aplikacji.

## Wymagania
- Python 3.10 lub nowszy
- pandas

## Instalacja
```bash
python -m venv .venv
```

Windows:
```powershell
.venv\Scripts\Activate.ps1
```

Instalacja biblioteki:
```bash
pip install -r requirements.txt
```

## Uruchomienie
```bash
python main.py
```
Po uruchomieniu podaj ścieżkę do pliku CSV. Program próbuje wykryć separator
(przecinek lub średnik) i obsługuje kodowanie UTF-8 oraz Windows-1250.

## Funkcje
1. Podgląd danych.
2. Profil kolumn: typ danych, liczba i procent braków oraz liczba unikalnych wartości.
3. Statystyki opisowe, liczba wierszy, kolumn i pełnych duplikatów.
4. Usuwanie pełnych duplikatów.
5. Obsługa braków: usuwanie wierszy lub imputacja medianą / najczęstszą wartością.
6. Zamiana nienumerycznych wartości w wybranej kolumnie na braki.
7. Kontrola zakresu wartości; wykrywanie nie usuwa danych automatycznie.
8. Wykrywanie wartości odstających metodą IQR (domyślnie współczynnik 1.5).
9. Opcjonalne usuwanie wartości poza zakresem i outlierów po potwierdzeniu.
10. Reset do danych surowych.
11. Eksport raportów i oczyszczonych danych.

## Pliki wynikowe
Po wybraniu opcji zapisu program tworzy folder `wyniki` zawierający:
- `cleaned.csv` – aktualny zbiór danych,
- `profil_przed.csv` – profil danych przed czyszczeniem,
- `profil_po.csv` – profil danych po czyszczeniu,
- `raport_zmian.csv` – dziennik operacji z liczbą zmian i parametrami,
- `raport_podsumowujacy.txt` – raport tekstowy before/after.

## Zasady działania
- Dane surowe są przechowywane oddzielnie i nie są modyfikowane.
- Operacje wykonywane są na kopii danych.
- Kontrola zakresu i wykrywanie outlierów nie zmieniają danych.
- Usuwanie wartości poza zakresem i outlierów wymaga potwierdzenia.
- Reguła IQR: wartości poniżej Q1 - 1.5 × IQR lub powyżej Q3 + 1.5 × IQR
  są oznaczane jako odstające.
- Imputacja: mediana dla kolumn liczbowych, najczęstsza wartość dla pozostałych.

## Ograniczenia
- Imputacja kolumn tekstowych nie uzupełni kolumny, w której wszystkie wartości są puste.
- Program jest wersją konsolową dla Laboratorium 6; GUI i wykresy będą rozwijane
  w kolejnych laboratoriach.
- Konwersja błędnych wartości do braków dotyczy wskazanej kolumny i zakłada,
  że powinna ona zawierać dane liczbowe.

## Biblioteki i narzędzia
- Python
- Pandas
- Git
- ChatGPT – pomoc w opracowaniu struktury i implementacji kodu; kod należy
  samodzielnie przeanalizować i przetestować.
