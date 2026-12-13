from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import pandas as pd

from main import DataSession
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
import matplotlib.pyplot as plt
from visualizations import (histogram_figure, scatter_figure, boxplot_figure,
                            barplot_figure, correlation_figure)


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
        self.y_choice = tk.StringVar()
        self.category_choice = tk.StringVar()

        self.canvas = None
        self.figure = None
        self.toolbar = None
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
        self._build_chart_tab()
        self._build_cleaning_tab()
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

        ttk.Label(self.parameters_tab, text="Kolumna liczbowa (X):", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.numeric_combo = ttk.Combobox(
            self.parameters_tab, textvariable=self.numeric_choice, state="readonly", width=40
        )
        self.numeric_combo.pack(anchor="w", pady=(4, 16))

        ttk.Label(self.parameters_tab, text="Kolumna liczbowa (Y) – wykres punktowy:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.y_combo = ttk.Combobox(
            self.parameters_tab, textvariable=self.y_choice, state="readonly", width=40
        )
        self.y_combo.pack(anchor="w", pady=(4, 16))

        ttk.Label(self.parameters_tab, text="Kolumna kategorialna:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.category_combo = ttk.Combobox(
            self.parameters_tab, textvariable=self.category_choice, state="readonly", width=40
        )
        self.category_combo.pack(anchor="w", pady=(4, 16))
        ttk.Label(
            self.parameters_tab,
            text="Wybrane kolumny są wykorzystywane w zakładce Wykresy.",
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
        for widget in (self.dataset_combo, self.numeric_combo, self.y_combo, self.category_combo):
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
        self._clear_chart()
        self.session = new_session
        self.source_label.set(str(file_path))
        self.dataset_choice.set("Dane aktualne")
        self._refresh_all()
        self.refresh_audit()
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
        output = data.describe(include="all").transpose().to_string() if not data.empty else "Brak rekordów."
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
            self._clear_chart()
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
        self.y_combo["values"] = numeric_columns
        self.y_choice.set(numeric_columns[1] if len(numeric_columns) > 1 else "")
        self.clean_combo["values"] = list(self.session.current.columns)
        self.clean_column.set(str(self.session.current.columns[0]))
        self.numeric_combo["values"] = numeric_columns
        self.category_combo["values"] = category_columns
        self.numeric_choice.set(numeric_columns[0] if numeric_columns else "")
        self.category_choice.set(category_columns[0] if category_columns else "")


    def _build_chart_tab(self):
        tab = ttk.Frame(self.notebook, padding=8)
        self.notebook.add(tab, text="Wykresy")
        controls = ttk.Frame(tab)
        controls.pack(fill="x")
        self.chart_type = tk.StringVar(value="Histogram")
        ttk.Combobox(controls, textvariable=self.chart_type, state="readonly",
                     values=["Histogram", "Punktowy", "Pudełkowy", "Słupkowy", "Korelacja"]).pack(side="left")
        ttk.Button(controls, text="Generuj", command=self.draw_chart).pack(side="left", padx=5)
        ttk.Button(controls, text="Zapisz wykres", command=self.export_chart).pack(side="left")
        ttk.Label(tab, text="Wszystkie kolumny wybierz w zakładce Wybór parametrów.").pack(anchor="w", pady=5)
        self.chart_frame = ttk.Frame(tab)
        self.chart_frame.pack(fill="both", expand=True)

    def _clear_chart(self):
        if self.toolbar is not None:
            self.toolbar.destroy()
            self.toolbar = None
        if self.canvas is not None:
            self.canvas.get_tk_widget().destroy()
            self.canvas = None
        if self.figure is not None:
            plt.close(self.figure)
            self.figure = None

    def draw_chart(self):
        try:
            data = self._get_selected_data()
            label = self.dataset_choice.get()
            x, y = self.numeric_choice.get(), self.y_choice.get()
            kind = self.chart_type.get()
            if kind == "Histogram":
                figure = histogram_figure(data, x, label)
            elif kind == "Punktowy":
                if x == y:
                    raise ValueError("Wybierz dwie różne kolumny.")
                figure = scatter_figure(data, x, y, label)
            elif kind == "Pudełkowy":
                figure = boxplot_figure(data, x, label)
            elif kind == "Słupkowy":
                figure = barplot_figure(data, self.category_choice.get(), x, label)
            else:
                figure = correlation_figure(data, label)
            self._clear_chart()
            self.figure = figure
            self.canvas = FigureCanvasTkAgg(figure, master=self.chart_frame)
            self.canvas.draw()
            self.toolbar = NavigationToolbar2Tk(self.canvas, self.chart_frame)
            self.canvas.get_tk_widget().pack(fill="both", expand=True)
        except Exception as error:
            messagebox.showerror("Błąd wykresu", str(error))

    def export_chart(self):
        if self.figure is None:
            messagebox.showwarning("Eksport", "Najpierw wygeneruj wykres.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[
            ("PNG", "*.png"), ("PDF", "*.pdf"), ("SVG", "*.svg")])
        if path:
            try:
                self.figure.savefig(path, dpi=150, bbox_inches="tight")
                messagebox.showinfo("Eksport", "Zapisano wykres.")
            except Exception as error:
                messagebox.showerror("Eksport", str(error))

    def _build_cleaning_tab(self):
        tab = ttk.Frame(self.notebook, padding=12)
        self.notebook.add(tab, text="Czyszczenie i eksport")
        self.clean_column = tk.StringVar()
        self.minimum = tk.StringVar(value="0")
        self.maximum = tk.StringVar(value="100")
        self.factor = tk.StringVar(value="1.5")
        ttk.Label(tab, text="Operacje na danych aktualnych").pack(anchor="w")
        for label, action in [("Usuń duplikaty", "duplicates"), ("Usuń wiersze z brakami", "remove"),
                              ("Uzupełnij braki", "impute"), ("Przywróć dane surowe", "reset")]:
            ttk.Button(tab, text=label, command=lambda a=action: self.clean(a)).pack(anchor="w", pady=2)
        ttk.Label(tab, text="Kolumna:").pack(anchor="w")
        self.clean_combo = ttk.Combobox(tab, textvariable=self.clean_column, state="readonly")
        self.clean_combo.pack(anchor="w")
        ttk.Button(tab, text="Zamień błędne wartości na braki", command=lambda: self.clean("invalid")).pack(anchor="w", pady=3)
        row = ttk.Frame(tab)
        row.pack(anchor="w", pady=4)
        for label, variable in [("Minimum", self.minimum), ("Maksimum", self.maximum), ("IQR", self.factor)]:
            ttk.Label(row, text=label).pack(side="left", padx=4)
            ttk.Entry(row, textvariable=variable, width=9).pack(side="left")
        ttk.Button(tab, text="Sprawdź zakres", command=lambda: self.clean("range")).pack(anchor="w", pady=2)
        ttk.Button(tab, text="Wykryj outliery", command=lambda: self.clean("iqr")).pack(anchor="w", pady=2)
        ttk.Button(tab, text="Eksport CSV i raportów", command=self.export_data).pack(anchor="w", pady=10)
        self.audit_text = tk.Text(tab, height=8, wrap="word", state="disabled")
        self.audit_text.pack(fill="both", expand=True)

    def clean(self, action):
        if self.session is None:
            messagebox.showwarning("Dane", "Najpierw wczytaj CSV.")
            return
        session = self.session
        column = self.clean_column.get()
        try:
            if action == "duplicates":
                session.drop_duplicates()
            elif action in ("remove", "impute"):
                session.handle_missing(action)
            elif action == "reset":
                session.reset()
            elif action == "invalid":
                if not messagebox.askyesno("Konwersja", f"Konwertować kolumnę {column} na liczby?"):
                    return
                session.convert_invalid_values(column)
            else:
                if action == "range":
                    low, high = float(self.minimum.get()), float(self.maximum.get())
                    count = int(session.check_range(column, low, high).sum())
                    rule = f"Zakres {low}–{high}"
                else:
                    factor = float(self.factor.get())
                    count = int(session.iqr_mask(column, factor).sum())
                    rule = f"IQR × {factor}"
                n = len(session.current)
                session.add_log("Wykrywanie", count, n, n, f"{column}: {rule}; bez usuwania")
                if count and messagebox.askyesno("Wynik kontroli", f"{rule}: wykryto {count} rekordów. Usunąć je?"):
                    if action == "range":
                        session.remove_out_of_range(column, low, high)
                    else:
                        session.remove_outliers(column, factor)
                elif not count:
                    messagebox.showinfo("Wynik kontroli", "Nie wykryto rekordów.")
            self._clear_chart()
            self._refresh_all()
            self.refresh_audit()
        except Exception as error:
            messagebox.showerror("Błąd operacji", str(error))

    def refresh_audit(self):
        self.audit_text.configure(state="normal")
        self.audit_text.delete("1.0", "end")
        for entry in self.session.audit_log:
            self.audit_text.insert("end", str(entry) + "\n")
        self.audit_text.configure(state="disabled")

    def export_data(self):
        if self.session is None:
            messagebox.showwarning("Eksport", "Najpierw wczytaj CSV.")
            return
        directory = filedialog.askdirectory()
        if directory:
            try:
                self.session.save_results(Path(directory))
                messagebox.showinfo("Eksport", "Zapisano CSV, profile i raporty.")
            except Exception as error:
                messagebox.showerror("Eksport", str(error))


def main() -> None:
    root = tk.Tk()
    DataStudioGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
