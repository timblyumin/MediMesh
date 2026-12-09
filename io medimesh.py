from __future__ import annotations

from pathlib import Path

import pandas as pd

from .data_cleaning import clean_hospital_data
from .schema import DEFAULT_SCHEMA, Schema


class MissingColumns(ValueError):
    pass


def required_columns(schema: Schema = DEFAULT_SCHEMA) -> list[str]:
    return [schema.timestamp] + schema.numeric_columns


def check_columns(df: pd.DataFrame, schema: Schema = DEFAULT_SCHEMA) -> None:
    missing = [c for c in required_columns(schema) if c not in df.columns]
    if not missing:
        return
    raise MissingColumns(
        "Missing column(s): " + ", ".join(missing) + ". "
        "Found: " + ", ".join(map(str, df.columns)) + ". "
        "Set the names your data uses in medimesh_ml/schema.py."
    )


def load_hospital_csv(
    path: str | Path,
    schema: Schema = DEFAULT_SCHEMA,
    clean: bool = True,
) -> pd.DataFrame:
    df = pd.read_csv(path)
    check_columns(df, schema)
    return clean_hospital_data(df, schema) if clean else df