from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

from visualizations import (
    barplot_figure,
    boxplot_figure,
    correlation_figure,
    histogram_figure,
    scatter_figure,
    show_and_save_figure,
)


@dataclass
class DataSession:
    """Przechowuje dane początkowe, aktualne oraz historię zmian."""

    raw: pd.DataFrame
    source_path: Path
    current: pd.DataFrame = field(init=False)
    audit_log: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.raw = self.raw.copy(deep=True)
        self.current = self.raw.copy(deep=True)

    @classmethod
    def from_csv(cls, path: Path) -> "DataSession":
        """Wczytuje CSV, próbując wykryć separator i popularne kodowania."""
        if not path.exists():
            raise FileNotFoundError(f"Nie znaleziono pliku: {path}")

        last_error: Exception | None = None

        for encoding in ("utf-8-sig", "cp1250"):
            try:
                frame = pd.read_csv(
                    path,
                    sep=None,
                    engine="python",
                    encoding=encoding,
                    on_bad_lines="error",
                )
                if frame.empty:
                    raise ValueError("Plik nie zawiera żadnych rekordów.")
                if len(frame.columns) < 1:
                    raise ValueError("Nie udało się odczytać kolumn z pliku.")
                return cls(frame, path)
            except (UnicodeDecodeError, pd.errors.ParserError, ValueError) as error:
                last_error = error

        raise ValueError(
            "Nie udało się poprawnie wczytać pliku CSV. "
            f"Sprawdź kodowanie, separator i strukturę pliku. Szczegóły: {last_error}"
        )

    def profile(self, frame: pd.DataFrame | None = None) -> pd.DataFrame:
        """Zwraca profil kolumn: typ, braki, duplikaty wartości i unikalność."""
        data = self.current if frame is None else frame

        return pd.DataFrame(
            {
                "typ_danych": data.dtypes.astype(str),
                "braki_liczba": data.isna().sum(),
                "braki_procent": (data.isna().mean() * 100).round(2),
                "wartosci_unikalne": data.nunique(dropna=True),
            }
        )

    def add_log(
        self,
        operation: str,
        affected: int,
        before: int,
        after: int,
        details: str,
    ) -> None:
        self.audit_log.append(
            {
                "czas": datetime.now().isoformat(timespec="seconds"),
                "operacja": operation,
                "liczba_dotknietych_rekordow": affected,
                "wiersze_przed": before,
                "wiersze_po": after,
                "szczegoly": details,
            }
        )

    def drop_duplicates(self) -> int:
        before = len(self.current)
        updated = self.current.drop_duplicates().copy()
        removed = before - len(updated)
        self.current = updated
        self.add_log(
            "Usuwanie pełnych duplikatów",
            removed,
            before,
            len(updated),
            "Usunięto wyłącznie identyczne, pełne wiersze.",
        )
        return removed

    def handle_missing(self, strategy: str) -> int:
        before = len(self.current)

        if strategy == "remove":
            updated = self.current.dropna().copy()
            affected = before - len(updated)
            details = "Usunięto wiersze zawierające co najmniej jedną brakującą wartość."

        elif strategy == "impute":
            updated = self.current.copy(deep=True)
            changed_cells = 0

            for column in updated.columns:
                missing_count = int(updated[column].isna().sum())
                if missing_count == 0:
                    continue

                if pd.api.types.is_numeric_dtype(updated[column]):
                    replacement = updated[column].median()
                else:
                    modes = updated[column].mode(dropna=True)
                    replacement = modes.iloc[0] if not modes.empty else None

                if replacement is not None and not pd.isna(replacement):
                    updated[column] = updated[column].fillna(replacement)
                    changed_cells += missing_count

            affected = changed_cells
            details = (
                "Uzupełniono braki medianą w kolumnach liczbowych "
                "i najczęstszą wartością w pozostałych kolumnach. "
                "Liczba dotkniętych komórek: "
                f"{changed_cells}."
            )
        else:
            raise ValueError("Nieznana strategia uzupełniania braków.")

        self.current = updated
        self.add_log(
            "Obsługa braków danych",
            affected,
            before,
            len(updated),
            details,
        )
        return affected

    def convert_invalid_values(self, column: str) -> int:
        """Zamienia nienumeryczne wartości w wybranej kolumnie na braki."""
        if column not in self.current.columns:
            raise ValueError("Nie znaleziono wskazanej kolumny.")

        before = len(self.current)
        original = self.current[column]
        converted = pd.to_numeric(original, errors="coerce")
        invalid_count = int((original.notna() & converted.isna()).sum())

        updated = self.current.copy(deep=True)
        updated[column] = converted
        self.current = updated

        self.add_log(
            "Obsługa błędnych wartości",
            invalid_count,
            before,
            len(updated),
            f"Kolumna: {column}. Niepoprawne wartości tekstowe zamieniono na braki.",
        )
        return invalid_count

    def check_range(self, column: str, minimum: float, maximum: float) -> pd.Series:
        """Zwraca maskę rekordów poza wskazanym zakresem; nie zmienia danych."""
        if column not in self.current.columns:
            raise ValueError("Nie znaleziono wskazanej kolumny.")
        if minimum > maximum:
            raise ValueError("Wartość minimalna nie może być większa od maksymalnej.")

        values = pd.to_numeric(self.current[column], errors="coerce")
        return values.notna() & ((values < minimum) | (values > maximum))

    def remove_out_of_range(
        self, column: str, minimum: float, maximum: float
    ) -> int:
        mask = self.check_range(column, minimum, maximum)
        before = len(self.current)
        removed = int(mask.sum())
        updated = self.current.loc[~mask].copy()
        self.current = updated

        self.add_log(
            "Usuwanie wartości poza zakresem",
            removed,
            before,
            len(updated),
            f"Kolumna: {column}; dozwolony zakres: {minimum}–{maximum}.",
        )
        return removed

    def iqr_mask(self, column: str, factor: float = 1.5) -> pd.Series:
        """Wykrywa wartości odstające regułą 1.5 * IQR."""
        if column not in self.current.columns:
            raise ValueError("Nie znaleziono wskazanej kolumny.")
        if factor <= 0:
            raise ValueError("Współczynnik IQR musi być większy od zera.")

        values = pd.to_numeric(self.current[column], errors="coerce")
        valid = values.dropna()

        if len(valid) < 2:
            return pd.Series(False, index=self.current.index)

        q1 = valid.quantile(0.25)
        q3 = valid.quantile(0.75)
        iqr = q3 - q1

        if pd.isna(iqr) or iqr == 0:
            return pd.Series(False, index=self.current.index)

        lower = q1 - factor * iqr
        upper = q3 + factor * iqr
        return values.notna() & ((values < lower) | (values > upper))

    def remove_outliers(self, column: str, factor: float = 1.5) -> int:
        mask = self.iqr_mask(column, factor)
        before = len(self.current)
        removed = int(mask.sum())
        updated = self.current.loc[~mask].copy()
        self.current = updated

        self.add_log(
            "Usuwanie wartości odstających (IQR)",
            removed,
            before,
            len(updated),
            f"Kolumna: {column}; współczynnik: {factor}.",
        )
        return removed

    def reset(self) -> None:
        before = len(self.current)
        self.current = self.raw.copy(deep=True)
        self.add_log(
            "Przywrócenie danych surowych",
            before,
            before,
            len(self.current),
            "Przywrócono kopię danych wczytanych z pliku.",
        )

    def save_results(self, output_dir: Path) -> None:
        output_dir.mkdir(parents=True, exist_ok=True)

        self.current.to_csv(
            output_dir / "cleaned.csv",
            index=False,
            encoding="utf-8-sig",
        )
        self.profile(self.raw).to_csv(
            output_dir / "profil_przed.csv",
            encoding="utf-8-sig",
        )
        self.profile(self.current).to_csv(
            output_dir / "profil_po.csv",
            encoding="utf-8-sig",
        )

        audit = pd.DataFrame(self.audit_log)
        audit.to_csv(
            output_dir / "raport_zmian.csv",
            index=False,
            encoding="utf-8-sig",
        )

        self.write_text_report(output_dir / "raport_podsumowujacy.txt")

    def write_text_report(self, path: Path) -> None:
        raw_profile = self.profile(self.raw)
        current_profile = self.profile(self.current)

        lines = [
            "RAPORT JAKOŚCI I CZYSZCZENIA DANYCH",
            "=" * 45,
            f"Plik źródłowy: {self.source_path}",
            f"Data raportu: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "DANE PRZED CZYSZCZENIEM",
            f"Liczba wierszy: {len(self.raw)}",
            f"Liczba kolumn: {len(self.raw.columns)}",
            f"Pełne duplikaty: {int(self.raw.duplicated().sum())}",
            f"Liczba brakujących komórek: {int(self.raw.isna().sum().sum())}",
            "",
            "PROFIL PRZED CZYSZCZENIEM",
            raw_profile.to_string(),
            "",
            "DANE PO CZYSZCZENIU",
            f"Liczba wierszy: {len(self.current)}",
            f"Liczba kolumn: {len(self.current.columns)}",
            f"Pełne duplikaty: {int(self.current.duplicated().sum())}",
            f"Liczba brakujących komórek: {int(self.current.isna().sum().sum())}",
            "",
            "STATYSTYKI OPISOWE PO CZYSZCZENIU",
            self.current.describe(include="all").to_string(),
            "",
            "PROFIL PO CZYSZCZENIU",
            current_profile.to_string(),
            "",
            "HISTORIA OPERACJI",
        ]

        if self.audit_log:
            for number, item in enumerate(self.audit_log, start=1):
                lines.append(
                    f"{number}. {item['czas']} | {item['operacja']} | "
                    f"dotknięte: {item['liczba_dotknietych_rekordow']} | "
                    f"wiersze: {item['wiersze_przed']} -> {item['wiersze_po']} | "
                    f"{item['szczegoly']}"
                )
        else:
            lines.append("Nie wykonano żadnych operacji czyszczenia.")

        path.write_text("\n".join(lines), encoding="utf-8")


def show_profile(session: DataSession) -> None:
    print("\n--- PROFIL DANYCH ---")
    print(f"Wiersze: {len(session.current)}")
    print(f"Kolumny: {len(session.current.columns)}")
    print(f"Pełne duplikaty: {session.current.duplicated().sum()}")
    print(f"Brakujące komórki: {session.current.isna().sum().sum()}")
    print("\nProfil kolumn:")
    print(session.profile().to_string())
    print("\nStatystyki opisowe:")
    print(session.current.describe(include="all").to_string())


def show_preview(session: DataSession) -> None:
    print("\n--- PODGLĄD DANYCH (pierwsze 10 wierszy) ---")
    print(session.current.head(10).to_string())


def choose_column(session: DataSession) -> str | None:
    print("\nDostępne kolumny:")
    for column in session.current.columns:
        print(f"- {column}")

    selected = input("Podaj dokładną nazwę kolumny: ").strip()
    if selected not in session.current.columns:
        print("Nie znaleziono takiej kolumny.")
        return None
    return selected


def choose_dataset(session: DataSession) -> tuple[pd.DataFrame, str] | None:
    print("\nWybierz dane do wizualizacji:")
    print("1. Dane surowe (przed czyszczeniem)")
    print("2. Dane aktualne (po dotychczasowych operacjach)")
    choice = input("Wybierz zestaw: ").strip()
    if choice == "1":
        return session.raw.copy(deep=True), "przed czyszczeniem"
    if choice == "2":
        return session.current.copy(deep=True), "po czyszczeniu"
    print("Nieprawidłowy wybór zestawu danych.")
    return None


def show_visualizations_menu(session: DataSession) -> None:
    selected_data = choose_dataset(session)
    if selected_data is None:
        return

    data, data_label = selected_data
    print("\n--- WIZUALIZACJE LAB 7 ---")
    print("1. Histogram")
    print("2. Wykres punktowy")
    print("3. Wykres pudełkowy")
    print("4. Wykres słupkowy (średnia w grupach)")
    print("5. Macierz korelacji")
    chart_choice = input("Wybierz rodzaj wykresu: ").strip()

    try:
        if chart_choice == "1":
            column = choose_column_for_chart(data, "Podaj kolumnę liczbową: ")
            if column is None:
                return
            figure = histogram_figure(data, column, data_label)
            file_name = f"histogram_{column}_{'przed' if data_label.startswith('przed') else 'po'}.png"

        elif chart_choice == "2":
            x_column = choose_column_for_chart(data, "Podaj kolumnę liczbową dla osi X: ")
            y_column = choose_column_for_chart(data, "Podaj kolumnę liczbową dla osi Y: ")
            if x_column is None or y_column is None:
                return
            figure = scatter_figure(data, x_column, y_column, data_label)
            file_name = f"scatter_{x_column}_{y_column}.png"

        elif chart_choice == "3":
            column = choose_column_for_chart(data, "Podaj kolumnę liczbową: ")
            if column is None:
                return
            figure = boxplot_figure(data, column, data_label)
            file_name = f"boxplot_{column}.png"

        elif chart_choice == "4":
            print("Dostępne kolumny kategorii:")
            for name in data.columns:
                print(f"- {name}")
            category = input("Podaj kolumnę kategorii: ").strip()
            if category not in data.columns:
                print("Nie znaleziono takiej kolumny.")
                return
            value = choose_column_for_chart(data, "Podaj kolumnę liczbową: ")
            if value is None:
                return
            figure = barplot_figure(data, category, value, data_label)
            file_name = f"barplot_{category}_{value}.png"

        elif chart_choice == "5":
            figure = correlation_figure(data, data_label)
            file_name = f"korelacja_{'przed' if data_label.startswith('przed') else 'po'}.png"

        else:
            print("Nieprawidłowy rodzaj wykresu.")
            return

        saved_path = show_and_save_figure(figure, file_name)
        print(f"Wykres zapisano w pliku: {saved_path.resolve()}")

    except (ValueError, KeyError, TypeError) as error:
        print(f"Nie można utworzyć wykresu: {error}")


def choose_column_for_chart(data: pd.DataFrame, prompt: str) -> str | None:
    numeric_columns = [
        column for column in data.columns
        if pd.api.types.is_numeric_dtype(pd.to_numeric(data[column], errors="coerce"))
        and pd.to_numeric(data[column], errors="coerce").nunique(dropna=True) > 1
    ]
    if not numeric_columns:
        print("Brak kolumn liczbowych odpowiednich do tego wykresu.")
        return None
    print("Dostępne kolumny liczbowe:")
    for column in numeric_columns:
        print(f"- {column}")
    selected = input(prompt).strip()
    if selected not in numeric_columns:
        print("Wybrana kolumna nie jest odpowiednią kolumną liczbową.")
        return None
    return selected


def run_menu(session: DataSession) -> None:
    while True:
        print(
            "\n========== STUDIO JAKOŚCI DANYCH ==========\n"
            "1. Pokaż podgląd danych\n"
            "2. Pokaż profil i statystyki\n"
            "3. Usuń pełne duplikaty\n"
            "4. Obsłuż braki danych\n"
            "5. Zamień błędne wartości w kolumnie liczbowej na braki\n"
            "6. Sprawdź zakres poprawnych wartości\n"
            "7. Usuń rekordy poza wskazanym zakresem\n"
            "8. Wykryj wartości odstające metodą IQR\n"
            "9. Usuń wartości odstające metodą IQR\n"
            "10. Przywróć dane surowe\n"
            "11. Zapisz raporty i cleaned.csv\n"
            "12. Utwórz wykres / analizę korelacji (Lab 7)\n"
            "0. Zakończ program"
        )

        choice = input("Wybierz opcję: ").strip()

        try:
            if choice == "1":
                show_preview(session)

            elif choice == "2":
                show_profile(session)

            elif choice == "3":
                print(f"Usunięto duplikaty: {session.drop_duplicates()}")

            elif choice == "4":
                print("1. Usuń wiersze z brakami")
                print("2. Uzupełnij braki medianą / najczęstszą wartością")
                strategy = input("Wybierz strategię: ").strip()
                if strategy == "1":
                    affected = session.handle_missing("remove")
                elif strategy == "2":
                    affected = session.handle_missing("impute")
                else:
                    print("Nieprawidłowa strategia.")
                    continue
                print(f"Liczba dotkniętych rekordów/komórek: {affected}")

            elif choice == "5":
                column = choose_column(session)
                if column:
                    affected = session.convert_invalid_values(column)
                    print(f"Niepoprawne wartości zamienione na braki: {affected}")

            elif choice in ("6", "7"):
                column = choose_column(session)
                if not column:
                    continue
                minimum = float(input("Podaj wartość minimalną: "))
                maximum = float(input("Podaj wartość maksymalną: "))
                mask = session.check_range(column, minimum, maximum)
                count = int(mask.sum())
                print(f"Rekordy poza zakresem: {count}")

                if choice == "6":
                    print("Dane nie zostały zmienione.")
                else:
                    confirm = input("Czy usunąć te rekordy? (t/n): ").strip().lower()
                    if confirm == "t":
                        print(
                            "Usunięto rekordy:",
                            session.remove_out_of_range(column, minimum, maximum),
                        )
                    else:
                        print("Anulowano. Dane nie zostały zmienione.")

            elif choice in ("8", "9"):
                column = choose_column(session)
                if not column:
                    continue
                factor_text = input("Współczynnik IQR (Enter = 1.5): ").strip()
                factor = float(factor_text) if factor_text else 1.5
                mask = session.iqr_mask(column, factor)
                print(f"Wykryte wartości odstające: {int(mask.sum())}")

                if choice == "8":
                    print("Dane nie zostały zmienione.")
                else:
                    confirm = input("Czy usunąć te rekordy? (t/n): ").strip().lower()
                    if confirm == "t":
                        print(
                            "Usunięto wartości odstające:",
                            session.remove_outliers(column, factor),
                        )
                    else:
                        print("Anulowano. Dane nie zostały zmienione.")

            elif choice == "10":
                session.reset()
                print("Przywrócono dane początkowe.")

            elif choice == "11":
                output = Path("wyniki")
                session.save_results(output)
                print(f"Zapisano wyniki w folderze: {output.resolve()}")

            elif choice == "12":
                show_visualizations_menu(session)

            elif choice == "0":
                print("Koniec programu.")
                break

            else:
                print("Nie ma takiej opcji. Wybierz numer z menu.")

        except (ValueError, KeyError, TypeError) as error:
            print(f"Nie można wykonać operacji: {error}")
        except OSError as error:
            print(f"Błąd operacji na pliku: {error}")


def main() -> None:
    print("STUDIO JAKOŚCI I WIZUALIZACJI DANYCH – LABORATORIA 6–7")
    file_name = input("Podaj ścieżkę do pliku CSV: ").strip().strip('"')

    try:
        session = DataSession.from_csv(Path(file_name))
    except (FileNotFoundError, ValueError, OSError) as error:
        print(f"Błąd wczytywania pliku: {error}")
        return

    print("\nPlik został poprawnie wczytany.")
    print(f"Wymiary danych: {session.current.shape[0]} wierszy, "
          f"{session.current.shape[1]} kolumn.")
    print("\nPierwsze 5 wierszy:")
    print(session.current.head().to_string())

    run_menu(session)


if __name__ == "__main__":
    main()
