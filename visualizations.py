from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib.figure import Figure


sns.set_theme(style="whitegrid")


def _numeric_column(data: pd.DataFrame, column: str) -> pd.Series:
    """Sprawdza, czy kolumna zawiera dane liczbowe nadające się do wykresu."""
    if column not in data.columns:
        raise ValueError(f"Nie znaleziono kolumny: {column}")

    values = pd.to_numeric(data[column], errors="coerce").dropna()
    if values.empty:
        raise ValueError(f"Kolumna '{column}' nie zawiera poprawnych danych liczbowych.")
    if values.nunique() < 2:
        raise ValueError(f"Kolumna '{column}' ma stałą wartość. Wykres nie będzie czytelny.")
    return values


def histogram_figure(data: pd.DataFrame, column: str, data_label: str) -> Figure:
    values = _numeric_column(data, column)
    fig, ax = plt.subplots(figsize=(8, 5))
    sns.histplot(values, bins="auto", kde=True, color="steelblue", ax=ax)
    ax.set_title(f"Histogram – {column} ({data_label})")
    ax.set_xlabel(column)
    ax.set_ylabel("Liczba rekordów")
    fig.tight_layout()
    return fig


def scatter_figure(
    data: pd.DataFrame, x_column: str, y_column: str, data_label: str
) -> Figure:
    x_values = _numeric_column(data, x_column)
    y_values = _numeric_column(data, y_column)
    paired = pd.DataFrame({x_column: pd.to_numeric(data[x_column], errors="coerce"),
                           y_column: pd.to_numeric(data[y_column], errors="coerce")}).dropna()
    if len(paired) < 2:
        raise ValueError("Do wykresu punktowego potrzebne są co najmniej dwa kompletne rekordy.")

    fig, ax = plt.subplots(figsize=(8, 5))
    sns.scatterplot(data=paired, x=x_column, y=y_column, ax=ax)
    ax.set_title(f"Wykres punktowy – {x_column} i {y_column} ({data_label})")
    ax.set_xlabel(x_column)
    ax.set_ylabel(y_column)
    fig.tight_layout()
    return fig


def boxplot_figure(data: pd.DataFrame, column: str, data_label: str) -> Figure:
    values = _numeric_column(data, column)
    fig, ax = plt.subplots(figsize=(8, 5))
    sns.boxplot(x=values, ax=ax)
    ax.set_title(f"Wykres pudełkowy – {column} ({data_label})")
    ax.set_xlabel(column)
    ax.set_ylabel("Wartość")
    fig.tight_layout()
    return fig


def barplot_figure(
    data: pd.DataFrame, category_column: str, value_column: str, data_label: str
) -> Figure:
    if category_column not in data.columns:
        raise ValueError(f"Nie znaleziono kolumny: {category_column}")
    _numeric_column(data, value_column)

    grouped_data = pd.DataFrame({
        "kategoria": data[category_column],
        "wartosc": pd.to_numeric(data[value_column], errors="coerce"),
    }).dropna()
    if grouped_data.empty:
        raise ValueError("Brak danych do utworzenia wykresu słupkowego.")

    summary = grouped_data.groupby("kategoria", as_index=False, observed=False)["wartosc"].mean()
    if summary.empty:
        raise ValueError("Nie udało się obliczyć średnich dla wybranych kategorii.")

    fig, ax = plt.subplots(figsize=(8, 5))
    sns.barplot(data=summary, x="kategoria", y="wartosc", color="steelblue", ax=ax, errorbar=None)
    ax.set_title(f"Średnia wartość {value_column} według {category_column} ({data_label})")
    ax.set_xlabel(category_column)
    ax.set_ylabel(f"Średnia: {value_column}")
    ax.tick_params(axis="x", rotation=25)
    fig.tight_layout()
    return fig


def correlation_figure(data: pd.DataFrame, data_label: str) -> Figure:
    # Konwertujemy kolumny, które zawierają liczby zapisane jako tekst.
    # Błędne wpisy stają się NaN tylko na potrzeby obliczenia korelacji.
    numeric_data = pd.DataFrame(index=data.index)
    for column in data.columns:
        converted = pd.to_numeric(data[column], errors="coerce")
        if converted.notna().sum() >= 2:
            numeric_data[column] = converted

    if numeric_data.shape[1] < 2:
        raise ValueError("Korelacja wymaga co najmniej dwóch kolumn liczbowych.")

    # Usuwamy kolumny stałe, ponieważ ich korelacja nie jest określona.
    numeric_data = numeric_data.loc[:, numeric_data.nunique(dropna=True) > 1]
    if numeric_data.shape[1] < 2:
        raise ValueError("Potrzebne są co najmniej dwie zmienne liczbowe o zmiennych wartościach.")

    correlation = numeric_data.corr(method="pearson")
    fig, ax = plt.subplots(figsize=(8, 6))
    sns.heatmap(correlation, annot=True, cmap="coolwarm", center=0,
                vmin=-1, vmax=1, fmt=".2f", ax=ax)
    ax.set_title(f"Macierz korelacji Pearsona ({data_label})")
    fig.tight_layout()
    return fig


def show_and_save_figure(fig: Figure, file_name: str) -> Path:
    """Zapisuje wykres PNG i wyświetla go w osobnym oknie."""
    output_dir = Path("wykresy_lab7")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / file_name
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.show()
    plt.close(fig)
    return output_path
