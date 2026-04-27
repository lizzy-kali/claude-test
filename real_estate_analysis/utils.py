# utils.py — shared data loading helpers

import csv
import statistics
from collections import defaultdict
from datetime import datetime


def to_float(v):
    try:
        return float(str(v).replace(",", "").strip())
    except Exception:
        return None


def to_int(v):
    try:
        return int(str(v).strip())
    except Exception:
        return None


def to_date(v):
    v = str(v).strip()
    for fmt in ["%m/%d/%Y", "%Y-%m-%d"]:
        try:
            return datetime.strptime(v.split(" ")[0], fmt)
        except Exception:
            pass
    return None


def load_quarterly(csvfile, field):
    """
    Load a CSV and return quarterly + annual aggregates for `field`.

    Returns
    -------
    quarters  : list[datetime]
    medians   : list[float]   — quarterly medians
    counts    : list[int]     — sales per quarter
    ann_years : list[int]
    ann_med   : dict[int, float]
    """
    with open(csvfile) as f:
        rows = list(csv.DictReader(f))

    records = []
    for r in rows:
        settled = to_date(r.get("SETTLED_DATE", ""))
        val = (to_int(r.get(field, "")) if field == "MARKET_TIME"
               else to_float(r.get(field, "")))
        if not settled or val is None:
            continue
        quarter = datetime(settled.year, ((settled.month - 1) // 3) * 3 + 1, 1)
        records.append({"quarter": quarter, "year": settled.year, "val": float(val)})

    by_q, by_yr = defaultdict(list), defaultdict(list)
    for r in records:
        by_q[r["quarter"]].append(r["val"])
        by_yr[r["year"]].append(r["val"])

    quarters = sorted(by_q.keys())
    medians  = [statistics.median(by_q[q]) for q in quarters]
    counts   = [len(by_q[q]) for q in quarters]

    valid_yrs = {yr: v for yr, v in by_yr.items() if len(v) >= 5}
    ann_years = sorted(valid_yrs.keys())
    ann_med   = {yr: statistics.median(valid_yrs[yr]) for yr in ann_years}

    return quarters, medians, counts, ann_years, ann_med


def yoy_changes(ann_years, ann_med):
    """Return dict {(y0, y1): pct_change} for consecutive years."""
    return {
        (ann_years[i - 1], ann_years[i]):
            (ann_med[ann_years[i]] - ann_med[ann_years[i - 1]])
            / ann_med[ann_years[i - 1]] * 100
        for i in range(1, len(ann_years))
    }
