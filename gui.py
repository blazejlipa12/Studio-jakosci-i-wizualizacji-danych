from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import pandas as pd

from main import DataSession


class DataStudioGUI:
    """Graficzny interfejs do wczytywania i przeglądania danych CSV."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Studio jakości i wizualizacji danych")
        self.root.geometry("1180x760")
        self.root.minsize(900, 600)

        self.session: DataSession | None = None
        self.source_label = tk.StringVar(value="Nie wczytano żadnego pliku.")
        self.summary_label = tk.StringVar(value="Wczytaj plik CSV, aby rozpocząć.")
        self.dataset_choice = tk.StringVar(value="Dane aktualne")
        self.numeric_choice = tk.StringVar()
        self.category_choice = tk.StringVar()

        self._build_interface()

    def _build_interface(self) -> None:
        main_frame = ttk.Frame(self.root, padding=12)
        main_frame.pack(fill="both", expand=True)

        header = ttk.Frame(main_frame)
        header.pack(fill="x", pady=(0, 10))
        ttk.Label(
            header,
            text="Studio jakości i wizualizacji danych",
            font=("Segoe UI", 18, "bold"),
        ).pack(anchor="w")

        controls = ttk.Frame(main_frame)
        controls.pack(fill="x", pady=(0, 8))
        ttk.Button(controls, text="Wczytaj plik CSV", command=self.load_csv).pack(side="left")
        ttk.Label(controls, textvariable=self.source_label, wraplength=800).pack(side="left", padx=12)
        ttk.Label(
            main_frame, textvariable=self.summary_label, font=("Segoe UI", 10, "bold")
        ).pack(anchor="w", pady=(0, 10))

        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill="both", expand=True)
        self.preview_tab = ttk.Frame(self.notebook, padding=8)
        self.profile_tab = ttk.Frame(self.notebook, padding=8)
        self.stats_tab = ttk.Frame(self.notebook, padding=8)
        self.parameters_tab = ttk.Frame(self.notebook, padding=8)
        self.notebook.add(self.preview_tab, text="Podgląd danych")
        self.notebook.add(self.profile_tab, text="Profil kolumn")
        self.notebook.add(self.stats_tab, text="Statystyki opisowe")
        self.notebook.add(self.parameters_tab, text="Wybór parametrów")

        self.preview_tree = self._create_tree(self.preview_tab)
        self.profile_tree = self._create_tree(self.profile_tab)
        self._build_stats_tab()
        self._build_parameters_tab()
        self._set_data_controls_state("disabled")

    def _build_stats_tab(self) -> None:
        self.stats_text = tk.Text(self.stats_tab, wrap="none", font=("Consolas", 10), state="disabled")
        y_scroll = ttk.Scrollbar(self.stats_tab, orient="vertical", command=self.stats_text.yview)
        x_scroll = ttk.Scrollbar(self.stats_tab, orient="horizontal", command=self.stats_text.xview)
        self.stats_text.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)
        self.stats_text.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")
        self.stats_tab.rowconfigure(0, weight=1)
        self.stats_tab.columnconfigure(0, weight=1)

    def _build_parameters_tab(self) -> None:
        ttk.Label(
            self.parameters_tab,
            text="Wybierz zestaw danych, z którego mają być pobierane kolumny:",
        ).pack(anchor="w", pady=(0, 6))
        self.dataset_combo = ttk.Combobox(
            self.parameters_tab,
            textvariable=self.dataset_choice,
            values=["Dane surowe", "Dane aktualne"],
            state="readonly",
            width=28,
        )
        self.dataset_combo.pack(anchor="w", pady=(0, 18))
        self.dataset_combo.bind("<<ComboboxSelected>>", self._on_dataset_changed)

        ttk.Label(self.parameters_tab, text="Kolumna liczbowa:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.numeric_combo = ttk.Combobox(
            self.parameters_tab, textvariable=self.numeric_choice, state="readonly", width=40
        )
        self.numeric_combo.pack(anchor="w", pady=(4, 16))

        ttk.Label(self.parameters_tab, text="Kolumna kategorialna:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.category_combo = ttk.Combobox(
            self.parameters_tab, textvariable=self.category_choice, state="readonly", width=40
        )
        self.category_combo.pack(anchor="w", pady=(4, 16))
        ttk.Label(
            self.parameters_tab,
            text="Wybór kolumn przygotowuje aplikację do kolejnych operacji i wizualizacji w następnym laboratorium.",
            wraplength=750,
        ).pack(anchor="w", pady=(8, 0))

    @staticmethod
    def _create_tree(parent: ttk.Frame) -> ttk.Treeview:
        container = ttk.Frame(parent)
        container.pack(fill="both", expand=True)
        tree = ttk.Treeview(container, show="headings")
        vertical = ttk.Scrollbar(container, orient="vertical", command=tree.yview)
        horizontal = ttk.Scrollbar(container, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        tree.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        container.rowconfigure(0, weight=1)
        container.columnconfigure(0, weight=1)
        return tree

    def _set_data_controls_state(self, state: str) -> None:
        for widget in (self.dataset_combo, self.numeric_combo, self.category_combo):
            widget.configure(state=state)

    def load_csv(self) -> None:
        file_path = filedialog.askopenfilename(
            title="Wybierz plik CSV",
            filetypes=[("Pliki CSV", "*.csv"), ("Wszystkie pliki", "*.*")],
        )
        if not file_path:
            return

        try:
            new_session = DataSession.from_csv(Path(file_path))
        except (FileNotFoundError, ValueError, OSError, pd.errors.ParserError) as error:
            messagebox.showerror(
                "Błąd wczytywania pliku",
                f"Nie udało się wczytać pliku CSV.\n\n{error}",
            )
            return

        # Poprzednia sesja jest zastępowana dopiero po poprawnym wczytaniu pliku.
        self.session = new_session
        self.source_label.set(str(file_path))
        self.dataset_choice.set("Dane aktualne")
        self._refresh_all()
        messagebox.showinfo("Wczytywanie zakończone", "Plik CSV został poprawnie wczytany.")

    def _get_selected_data(self) -> pd.DataFrame:
        if self.session is None:
            raise RuntimeError("Najpierw wczytaj plik CSV.")
        return self.session.raw if self.dataset_choice.get() == "Dane surowe" else self.session.current

    def _refresh_all(self) -> None:
        if self.session is None:
            return
        data = self.session.current
        rows, columns = data.shape
        missing = int(data.isna().sum().sum())
        duplicates = int(data.duplicated().sum())
        self.summary_label.set(
            f"Wiersze: {rows}   |   Kolumny: {columns}   |   "
            f"Brakujące komórki: {missing}   |   Pełne duplikaty: {duplicates}"
        )
        self._fill_tree(self.preview_tree, data.head(100))
        profile = self.session.profile(data).reset_index().rename(columns={"index": "kolumna"})
        self._fill_tree(self.profile_tree, profile)
        self._fill_statistics(data)
        self._refresh_column_choices()
        self._set_data_controls_state("readonly")

    def _fill_statistics(self, data: pd.DataFrame) -> None:
        output = data.describe(include="all").transpose().to_string()
        self.stats_text.configure(state="normal")
        self.stats_text.delete("1.0", "end")
        self.stats_text.insert("1.0", output)
        self.stats_text.configure(state="disabled")

    @staticmethod
    def _fill_tree(tree: ttk.Treeview, data: pd.DataFrame) -> None:
        tree.delete(*tree.get_children())
        columns = [str(column) for column in data.columns]
        tree["columns"] = columns
        for column in columns:
            tree.heading(column, text=column)
            tree.column(column, width=140, minwidth=80, stretch=True)
        for row in data.itertuples(index=False, name=None):
            values = ["" if pd.isna(value) else str(value) for value in row]
            tree.insert("", "end", values=values)

    def _on_dataset_changed(self, _event: tk.Event) -> None:
        if self.session is not None:
            self._refresh_column_choices()

    def _refresh_column_choices(self) -> None:
        if self.session is None:
            return
        data = self._get_selected_data()
        numeric_columns = [
            str(column) for column in data.columns
            if pd.to_numeric(data[column], errors="coerce").notna().sum() > 0
        ]
        category_columns = [
            str(column) for column in data.columns
            if not pd.api.types.is_numeric_dtype(data[column])
        ]
        self.numeric_combo["values"] = numeric_columns
        self.category_combo["values"] = category_columns
        self.numeric_choice.set(numeric_columns[0] if numeric_columns else "")
        self.category_choice.set(category_columns[0] if category_columns else "")


def main() -> None:
    root = tk.Tk()
    DataStudioGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
