from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Optional

import pandas as pd


@dataclass(frozen=True)
class AlertThresholds:
    wait_warning: float = 60.0
    wait_critical: float = 90.0
    occupancy_warning: float = 85.0
    occupancy_critical: float = 95.0
    staffing_gap_warning: int = 1
    staffing_gap_critical: int = 3


DEFAULT_THRESHOLDS = AlertThresholds()

ALERT_COLUMNS = ["timestamp", "metric", "severity", "value", "threshold", "message"]


@dataclass(frozen=True)
class Alert:
    metric: str
    severity: str
    value: float
    threshold: float
    message: str
    timestamp: Any = None

    def to_dict(self) -> dict:
        return asdict(self)


def _level(value, warning, critical) -> Optional[tuple[str, float]]:
    if value is None or pd.isna(value):
        return None
    if value >= critical:
        return "critical", critical
    if value >= warning:
        return "warning", warning
    return None


def evaluate_alerts(
    *,
    predicted_wait: Optional[float] = None,
    predicted_occupancy: Optional[float] = None,
    required_staff: Optional[float] = None,
    scheduled_staff: Optional[float] = None,
    thresholds: AlertThresholds = DEFAULT_THRESHOLDS,
    timestamp: Any = None,
) -> list[Alert]:
    alerts: list[Alert] = []

    hit = _level(predicted_wait, thresholds.wait_warning, thresholds.wait_critical)
    if hit:
        sev, thr = hit
        alerts.append(Alert("er_wait", sev, float(predicted_wait), thr,
                            f"Wait time {predicted_wait:.0f} min, over {thr:.0f}", timestamp))

    hit = _level(predicted_occupancy, thresholds.occupancy_warning, thresholds.occupancy_critical)
    if hit:
        sev, thr = hit
        alerts.append(Alert("bed_occupancy", sev, float(predicted_occupancy), thr,
                            f"Beds {predicted_occupancy:.0f}% full, over {thr:.0f}%", timestamp))

    if required_staff is not None and scheduled_staff is not None:
        gap = required_staff - scheduled_staff
        hit = _level(gap, thresholds.staffing_gap_warning, thresholds.staffing_gap_critical)
        if hit:
            sev, thr = hit
            alerts.append(Alert("staffing_gap", sev, float(gap), float(thr),
                                f"Short {gap:.0f} staff against a need of {required_staff:.0f}", timestamp))
    return alerts


def evaluate_dataframe(
    df: pd.DataFrame,
    thresholds: AlertThresholds = DEFAULT_THRESHOLDS,
    ts_col: str = "timestamp",
    wait_col: str = "pred_wait",
    occ_col: str = "pred_occupancy",
    required_col: str = "required_staff_next_hour",
    scheduled_col: str = "scheduled_staff_next_hour",
) -> pd.DataFrame:
    rows = []
    for ts, w, o, r, s in zip(df[ts_col], df[wait_col], df[occ_col], df[required_col], df[scheduled_col]):
        rows.extend(
            a.to_dict()
            for a in evaluate_alerts(
                predicted_wait=w, predicted_occupancy=o, required_staff=r,
                scheduled_staff=s, thresholds=thresholds, timestamp=ts,
            )
        )
    return pd.DataFrame(rows, columns=ALERT_COLUMNS)