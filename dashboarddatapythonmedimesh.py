from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from medimesh_ml.alerts import DEFAULT_THRESHOLDS, evaluate_alerts
from medimesh_ml.evaluation import time_split
from medimesh_ml.explain import top_factors
from medimesh_ml.features import build_feature_frame
from medimesh_ml.data_cleaning import clean_hospital_data
from medimesh_ml.pipeline import feature_columns, predict, train_models
from medimesh_ml.scenarios import SCENARIO_DESCRIPTIONS, generate_hospital_data
from medimesh_ml.schema import DEFAULT_SCHEMA

DESCRIPTION = "Export the latest predictions to the JSON file that static/dashboard.html reads."

def _plain(value):
    return int(value) if float(value).is_integer() else float(value)


THRESHOLDS = {
    "wait_warning": _plain(DEFAULT_THRESHOLDS.wait_warning),
    "wait_critical": _plain(DEFAULT_THRESHOLDS.wait_critical),
    "occupancy_warning": _plain(DEFAULT_THRESHOLDS.occupancy_warning),
    "occupancy_critical": _plain(DEFAULT_THRESHOLDS.occupancy_critical),
    "staffing_gap_warning": _plain(DEFAULT_THRESHOLDS.staffing_gap_warning),
    "staffing_gap_critical": _plain(DEFAULT_THRESHOLDS.staffing_gap_critical),
}


def _num(value, digits=1):
    if value is None or pd.isna(value):
        return None
    return round(float(value), digits)


def build_payload(df: pd.DataFrame, unit: str, hours: int = 12) -> dict:
    s = DEFAULT_SCHEMA
    models = train_models(df)
    preds = predict(models, df)
    recent = preds.tail(hours)

    rows = []
    for _, r in recent.iterrows():
        rows.append({
            "time": pd.Timestamp(r["timestamp"]).isoformat(),
            "forecast": False,
            "wait": _num(r[s.wait_time]),
            "occupancy": _num(r[s.bed_occupancy]),
            "volume": _num(r[s.patient_volume], 0),
            "staff": _num(r[s.staff_on_duty], 0),
            "pred_wait": _num(r["pred_wait"]),
            "pred_occupancy": _num(r["pred_occupancy"]),
        })

    last = recent.iloc[-1]
    rows.append({
        "time": (pd.Timestamp(last["timestamp"]) + pd.Timedelta(hours=1)).isoformat(),
        "forecast": True,
        "wait": None,
        "occupancy": None,
        "volume": None,
        "staff": None,
        "pred_wait": None,
        "pred_occupancy": None,
        "pred_volume": _num(last["pred_next_volume"], 0),
        "required_staff": int(last["required_staff_next_hour"]),
        "scheduled_staff": int(last["scheduled_staff_next_hour"]),
    })

    alerts = []
    for _, r in recent.iterrows():
        for a in evaluate_alerts(
            predicted_wait=r["pred_wait"],
            predicted_occupancy=r["pred_occupancy"],
            timestamp=pd.Timestamp(r["timestamp"]).isoformat(),
        ):
            alerts.append(a.to_dict())
    for a in evaluate_alerts(
        required_staff=last["required_staff_next_hour"],
        scheduled_staff=last["scheduled_staff_next_hour"],
        timestamp=rows[-1]["time"],
    ):
        alerts.append(a.to_dict())

    feats = build_feature_frame(clean_hospital_data(df, s), s)
    _, holdout = time_split(feats, 0.2)
    cols = feature_columns(s, True)
    factors = top_factors(models.wait_model, holdout[cols], holdout[s.wait_time], n=4)

    return {
        "unit": unit,
        "generated_at": pd.Timestamp(last["timestamp"]).isoformat(),
        "thresholds": THRESHOLDS,
        "hours": rows,
        "alerts": alerts,
        "factors": [
            {"factor": r["factor"], "share": round(float(r["importance_share"]), 3)}
            for _, r in factors.iterrows()
        ],
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=DESCRIPTION)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--data", help="CSV with the columns defined in medimesh_ml/schema.py")
    src.add_argument("--synthetic", action="store_true", help="use simulated data")
    ap.add_argument("--days", type=int, default=90)
    ap.add_argument("--scenario", default="baseline", choices=sorted(SCENARIO_DESCRIPTIONS))
    ap.add_argument("--unit", default="Emergency Department")
    ap.add_argument("--hours", type=int, default=12)
    ap.add_argument("--out", default="static/sample_dashboard_data.json")
    args = ap.parse_args()

    df = pd.read_csv(args.data) if args.data else generate_hospital_data(
        days=args.days, scenario=args.scenario, seed=11
    )
    payload = build_payload(df, args.unit, args.hours)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2))
    print(f"wrote {out} ({len(payload['hours'])} hours)")


if __name__ == "__main__":
    main()