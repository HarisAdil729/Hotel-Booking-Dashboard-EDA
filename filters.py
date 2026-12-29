"""Data loading, cleaning and filtering."""
from pathlib import Path
import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).parent / "data"
CODE_COLUMNS = ["agent", "company"]
FLAG_COLUMNS = ["is_canceled", "is_repeated_guest"]
MAX_PRICE = 1000

def find_data_file():
    files = sorted(DATA_DIR.glob("*.csv"))
    if not files:
        raise FileNotFoundError(f"No CSV dataset found. Put hotel_bookings.csv inside: {DATA_DIR}")
    return files[0]

def load_raw():
    return pd.read_csv(find_data_file())

def add_date_column(df):
    parts = ["arrival_date_year", "arrival_date_month", "arrival_date_day_of_month"]
    if set(parts) <= set(df.columns):
        text = df[parts[0]].astype(str) + "-" + df[parts[1]] + "-" + df[parts[2]].astype(str)
        df["arrival_date"] = pd.to_datetime(text, format="%Y-%B-%d", errors="coerce")
        return "arrival_date"
    for col in df.columns:
        if "date" in col.lower() and not pd.api.types.is_numeric_dtype(df[col]):
            converted = pd.to_datetime(df[col], errors="coerce")
            if converted.notna().mean() > .9:
                df[col] = converted
                return col
    return None

def clean_data(raw):
    df, log = raw.copy(), []
    def note(step, rows): log.append({"step": step, "rows": int(rows)})
    note("Removed exact duplicate rows", df.duplicated().sum())
    df = df.drop_duplicates()
    for col in CODE_COLUMNS:
        if col in df:
            note(f"Missing '{col}' set to 'None'", df[col].isna().sum())
            df[col] = df[col].astype("Int64").astype("string").fillna("None").astype(object)
    if "children" in df:
        note("Missing 'children' set to 0", df["children"].isna().sum())
        df["children"] = df["children"].fillna(0).astype(int)
    if "meal" in df:
        note("Meal 'Undefined' merged into 'SC' (no meal)", (df["meal"] == "Undefined").sum())
        df["meal"] = df["meal"].replace("Undefined", "SC")
    if "adr" in df:
        bad = (df["adr"] < 0) | (df["adr"] > MAX_PRICE)
        note(f"Removed prices below 0 or above {MAX_PRICE}", bad.sum())
        df = df[~bad]
    if {"adults", "children", "babies"} <= set(df.columns):
        total = df["adults"] + df["children"] + df["babies"]
        note("Removed bookings with no guests", (total == 0).sum())
        df = df.assign(total_guests=total)[total > 0]
    if {"stays_in_weekend_nights", "stays_in_week_nights"} <= set(df.columns):
        df["total_nights"] = df["stays_in_weekend_nights"] + df["stays_in_week_nights"]
    df = df.copy()
    for col in df.columns:
        missing = df[col].isna().sum()
        if missing:
            if pd.api.types.is_numeric_dtype(df[col]):
                df[col] = df[col].fillna(df[col].median())
                note(f"Missing '{col}' filled with the median", missing)
            elif not pd.api.types.is_datetime64_any_dtype(df[col]):
                df[col] = df[col].fillna("Unknown")
                note(f"Missing '{col}' set to 'Unknown'", missing)
    for col in FLAG_COLUMNS:
        if col in df:
            df[col + "_label"] = np.where(df[col] == 1, "Yes", "No")
    date_col = add_date_column(df)
    if date_col:
        invalid = df[date_col].isna().sum()
        note(f"Rows without a valid '{date_col}' removed", invalid)
        df = df[df[date_col].notna()].sort_values(date_col)
    return df.reset_index(drop=True), date_col, log

def numeric_columns(df):
    return [c for c in df.select_dtypes(include="number").columns if df[c].nunique() > 1]

def category_columns(df):
    return [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])
            and not pd.api.types.is_datetime64_any_dtype(df[c]) and df[c].nunique() > 1]

def apply_filters(df, date_col, f):
    mask = pd.Series(True, index=df.index)
    if date_col:
        if f.get("date_from"): mask &= df[date_col] >= pd.to_datetime(f["date_from"])
        if f.get("date_to"): mask &= df[date_col] <= pd.to_datetime(f["date_to"])
    for group in ("categories", "multi"):
        for col, values in (f.get(group) or {}).items():
            if col in df and values: mask &= df[col].astype(str).isin(values)
    rng = f.get("range") or {}
    col = rng.get("column")
    if col in df and pd.api.types.is_numeric_dtype(df[col]):
        if rng.get("min") is not None: mask &= df[col] >= float(rng["min"])
        if rng.get("max") is not None: mask &= df[col] <= float(rng["max"])
    word = (f.get("search") or "").strip().lower()
    if word:
        found = pd.Series(False, index=df.index)
        for c in category_columns(df):
            values = pd.Series(df[c].unique()).astype(str)
            hits = values[values.str.lower().str.contains(word, regex=False)]
            found |= df[c].astype(str).isin(hits)
        mask &= found
    return df[mask]
