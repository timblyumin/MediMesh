import pandas as pd
import pytest

from medimesh_ml.io import MissingColumns, check_columns, load_hospital_csv, required_columns
from medimesh_ml.scenarios import generate_hospital_data


def test_required_columns_lists_timestamp_and_metrics():
    cols = required_columns()
    assert "timestamp" in cols
    assert "ed_wait_minutes" in cols
    assert len(cols) == 5


def test_check_columns_passes_on_good_data():
    check_columns(generate_hospital_data(days=1))


def test_missing_column_names_what_is_missing_and_what_is_there():
    df = generate_hospital_data(days=1).drop(columns=["staff_on_duty"])
    with pytest.raises(MissingColumns) as err:
        check_columns(df)
    assert "staff_on_duty" in str(err.value)
    assert "patient_volume" in str(err.value)
    assert "schema.py" in str(err.value)


def test_load_csv_cleans_by_default(tmp_path):
    df = generate_hospital_data(days=2)
    df = pd.concat([df, df.iloc[[0]]])
    path = tmp_path / "hospital.csv"
    df.to_csv(path, index=False)

    loaded = load_hospital_csv(path)
    assert loaded["timestamp"].is_unique
    assert len(loaded) == 48

    raw = load_hospital_csv(path, clean=False)
    assert len(raw) == 49


def test_load_csv_rejects_a_file_with_wrong_columns(tmp_path):
    path = tmp_path / "wrong.csv"
    pd.DataFrame({"a": [1], "b": [2]}).to_csv(path, index=False)
    with pytest.raises(MissingColumns):
        load_hospital_csv(path)