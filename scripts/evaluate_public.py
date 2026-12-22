"""Run a transparent exploratory check on public SWIM2 field data in .qa."""

import csv
import sys
from datetime import date, timedelta
from pathlib import Path
from statistics import mean
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.evaluation import EvaluationDay, EvaluationInput, evaluate

DATA = Path(".qa")
COLUMN = "C58157"
YEAR = "2023"
FILES = (
    "ETo_212223.csv",
    "Irrigatie_212223.csv",
    "Neerslag_212223.csv",
    "Soilobs_212223.csv",
)


def rows(name):
    with (DATA / name).open(encoding="utf-8-sig", newline="") as stream:
        return [r for r in csv.DictReader(stream) if r.get("year") == YEAR]


def keyed(name):
    return {int(r["Date"]): r[COLUMN] for r in rows(name)}


def main():
    DATA.mkdir(exist_ok=True)
    for name in FILES:
        target = DATA / name
        if not target.exists():
            url = "https://raw.githubusercontent.com/MaritHendrickx/SWIM2/main/" + name
            with urlopen(url, timeout=15) as source:
                content = source.read(2_000_001)
            if len(content) > 2_000_000:
                raise ValueError("Research file exceeds the configured size limit")
            target.write_bytes(content)
    eto = keyed("ETo_212223.csv")
    rain = keyed("Neerslag_212223.csv")
    irrigation = keyed("Irrigatie_212223.csv")
    observed = {}
    for row in rows("Soilobs_212223.csv"):
        if row["Sensornr"] == COLUMN and row["0_30(grav%)"]:
            observed.setdefault(int(row["Date"]), []).append(float(row["0_30(grav%)"]))
    dates = sorted(observed)
    start, end = dates[0], dates[-1]
    # A documented illustrative conversion for the 0–30 cm root zone.
    # Bulk density 1.44 g/cm³, wilting point 0.08 m³/m³, field capacity 0.34.
    capacity = (0.34 - 0.08) * 300
    storage = lambda gravity: max(0, min(capacity, (gravity / 100 * 1.44 - 0.08) * 300))
    daily = []
    skipped = []
    for serial in range(start + 1, end + 1):
        if (
            serial not in eto
            or serial not in rain
            or not eto[serial]
            or not rain[serial]
        ):
            skipped.append(serial)
            continue
        daily.append(
            EvaluationDay(
                date=(date(1899, 12, 30) + timedelta(days=serial)).isoformat(),
                rain_mm=float(rain[serial]),
                et0_mm=float(eto[serial]),
                temp_c=20,
                # Sparse irrigation table. Empty entries are treated as no listed event.
                irrigation_mm=float(irrigation.get(serial) or 0),
                observed_water_mm=storage(mean(observed[serial]))
                if serial in observed
                else None,
            )
        )
    if skipped or len(daily) != end - start:
        raise SystemExit(
            f"Missing forcing on {len(skipped)} dates. Refusing to interpolate."
        )
    result = evaluate(
        EvaluationInput(
            capacity_mm=capacity,
            initial_water_mm=storage(mean(observed[start])),
            kc=1,
            days=daily,
        )
    )
    print(
        {
            "site": COLUMN,
            "year": YEAR,
            "days": len(daily),
            "measured_days": result.measured_days,
            "mae_mm": result.mae_mm,
            "rmse_mm": result.rmse_mm,
            "assumptions": "Kc=1, 0–30 cm; blanks in event table interpreted as no event",
        }
    )


if __name__ == "__main__":
    main()
