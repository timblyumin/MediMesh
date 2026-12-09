from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from medimesh_ml.data_cleaning import data_quality_report
from medimesh_ml.io import MissingColumns, load_hospital_csv
from medimesh_ml.schema import DEFAULT_SCHEMA

DESCRIPTION = "Check a hospital CSV against the expected columns and print what is wrong with it."


def main() -> int:
    ap = argparse.ArgumentParser(description=DESCRIPTION)
    ap.add_argument("data", help="path to the CSV")
    args = ap.parse_args()

    try:
        df = load_hospital_csv(args.data, clean=False)
    except FileNotFoundError:
        print(f"No file at {args.data}")
        return 1
    except MissingColumns as err:
        print(err)
        return 1

    report = data_quality_report(df, DEFAULT_SCHEMA)
    print(f"Rows:       {report['rows']}")
    print(f"Range:      {report['start']} to {report['end']}")
    print(f"Duplicates: {report['duplicate_timestamps']}")
    print(f"Bad times:  {report['invalid_timestamps']}")
    print(f"Gaps > 1h:  {report['gaps_longer_than_1h']}")
    print("Missing values:")
    for column, count in report["missing_by_column"].items():
        print(f"  {column}: {count}")

    problems = (report["duplicate_timestamps"] + report["invalid_timestamps"]
                + sum(report["missing_by_column"].values()))
    if problems:
        print(f"\n{problems} value(s) will be repaired by clean_hospital_data.")
    else:
        print("\nNothing to repair.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())