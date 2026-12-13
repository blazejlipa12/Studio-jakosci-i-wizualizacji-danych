# Studio jakości i wizualizacji danych – Laboratoria 6–9

## Cel projektu
Aplikacja konsolowa w Pythonie wykorzystująca Pandas, Matplotlib i Seaborn. Umożliwia
wczytywanie plików CSV, profilowanie i czyszczenie danych, zapisywanie historii zmian
oraz tworzenie wykresów dla danych surowych i aktualnych.

## Wymagania
- Python 3.10 lub nowszy
- Pandas
- Matplotlib
- Seaborn

## Instalacja
```bash
python -m venv .venv
```

Windows PowerShell:
```powershell
.venv\Scripts\Activate.ps1
```

Instalacja bibliotek:
```bash
pip install -r requirements.txt
```

## Uruchomienie
```bash
python main.py
```
Po uruchomieniu podaj ścieżkę do pliku CSV. Program wykrywa separator (przecinek lub
średnik) i próbuje kodowania UTF-8 oraz Windows-1250.

## Funkcje Laboratorium 6
- podgląd danych i profil kolumn,
- statystyki opisowe, braki, unikalne wartości i pełne duplikaty,
- usuwanie pełnych duplikatów,
- usuwanie wierszy z brakami lub imputacja medianą / najczęstszą wartością,
- zamiana błędnych wartości w wybranej kolumnie na braki,
- sprawdzanie i opcjonalne usuwanie wartości poza zakresem,
- wykrywanie i opcjonalne usuwanie outlierów metodą IQR,
- reset do danych surowych,
- eksport cleaned.csv i raportów before/after.

## Funkcje Laboratorium 7
W menu wybierz opcję `12. Utwórz wykres / analizę korelacji`. Najpierw wskaż,
czy wykres ma powstać dla danych surowych (przed czyszczeniem), czy aktualnych
(po dotychczasowych operacjach). Następnie wybierz:
1. Histogram – rozkład jednej kolumny liczbowej.
2. Wykres punktowy – zależność dwóch kolumn liczbowych.
3. Wykres pudełkowy – mediana, kwartyle i potencjalne wartości odstające.
4. Wykres słupkowy – średnia wartości liczbowej w grupach kategorii.
5. Macierz korelacji Pearsona – siła i kierunek liniowej zależności między kolumnami liczbowymi.

Wykres jest wyświetlany w oknie Matplotlib i zapisywany jako PNG w folderze
`wykresy_lab7`. Program sprawdza, czy wybrane kolumny istnieją i zawierają dane
odpowiedniego typu. Wykresy liczbowe nie są tworzone dla kolumn pustych lub stałych.

## Interpretacja korelacji
Współczynnik korelacji Pearsona mieści się w przedziale od -1 do 1. Wartość dodatnia
wskazuje na dodatnią zależność liniową, ujemna na ujemną, a wartość bliska zeru na
brak wyraźnej zależności liniowej. Korelacja nie dowodzi związku przyczynowo-skutkowego.

## Lab 8-9 – GUI i eksport

Uruchom `python gui.py`. Wczytaj CSV, wybierz kolumny w zakładce Wybór parametrów, a następnie wygeneruj wykres w zakładce Wykresy. W zakładce Czyszczenie i eksport można wykonać operacje na aktualnych danych, sprawdzić zakres i IQR, przywrócić dane surowe i zapisać CSV oraz raporty. Wykresy można zapisać do PNG, PDF lub SVG. Wykryte outliery są usuwane wyłącznie po potwierdzeniu.

Testy: `python -m unittest test_lab9 -v`.

Ograniczenia: podgląd obejmuje 100 rekordów; wersja GUI była sprawdzana w środowisku Linux z wirtualnym ekranem, nie na Windows. Imputacja pozostawia braki w kolumnach bez żadnej dostępnej wartości. Publiczny California Housing nie zastępuje zmodyfikowanego zbioru prowadzącej. Wpisz autorów projektu przed oddaniem.

## Pliki wynikowe
Folder `wyniki` (po użyciu opcji zapisu):
- `cleaned.csv` – aktualne dane,
- `profil_przed.csv` i `profil_po.csv` – profile przed i po,
- `raport_zmian.csv` – historia operacji,
- `raport_podsumowujacy.txt` – raport tekstowy.

Folder `wykresy_lab7` (po utworzeniu wykresów): pliki PNG z wykresami.

## Znane ograniczenia
- Jest to wersja konsolowa; GUI Tkinter i osadzenie wykresu w oknie aplikacji są
  przewidziane na kolejne laboratoria.
- Wykres słupkowy przedstawia średnią wartości liczbowej w poszczególnych kategoriach.
- Macierz korelacji obejmuje kolumny liczbowe i wykorzystuje współczynnik Pearsona.
- Korelacja nie oznacza przyczynowości.

## Biblioteki i źródła
- Pandas: https://pandas.pydata.org/docs/
- Matplotlib: https://matplotlib.org/stable/
- Seaborn: https://seaborn.pydata.org/tutorial.html
- ChatGPT – pomoc przy opracowaniu kodu oraz dokumentacji

