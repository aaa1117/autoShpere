#!/usr/bin/env python3
"""Follow-up DIAGNOSTICS after emulator run 1. These are separate from the six original scenarios,
whose definitions and results are left unchanged.

    python3 sim/diagnostics.py spike_hold     # D1: GPS jump lasting longer than the 3 s interval
    python3 sim/diagnostics.py start_buffer   # D2: would a pre-tracking location fix recover the start?

D1 checks that the distance filter's speed rule really rejects a jump. In run 1 the 1-second
jump was never delivered by Fused Location, so the rule was never exercised.

D2 does NOT change the app. It parks the car at the start point for 20 s with GPS active,
reads the system's last known fused location just before the simulated "in vehicle" event, lets
the app record the drive as usual, and then computes offline what a "start bridge" would add:
the straight line from the pre-trip fix to the first recorded fix. The bridge only counts if it
passes the same rules as the production filter (accuracy <= 30 m, implied speed <= 70 m/s),
plus a freshness limit on the pre-trip fix (<= 120 s old).

Emulator only: GPS fixes are perfect and the battery is simulated. This is not evidence of
real-world accuracy or battery use.
"""

from __future__ import annotations

import csv
import io
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parents[1] / "analysis"))
import analyze  # noqa: E402
import run_scenarios as rs  # noqa: E402

OUT = Path(__file__).parent / "results"
MAX_ACC_M, MAX_SPEED_MPS, MAX_AGE_S = 30.0, 70.0, 120.0
PREFS_FILE = "trip_logger"


def drive(lat: float, lon: float, bearing: float, dist: float, kmh: float) -> tuple[float, float]:
    n = max(1, round(dist / (kmh / 3.6)))
    for i in range(1, n + 1):
        rs.geo_fix(*rs.move(lat, lon, bearing, dist * i / n), kmh)
        time.sleep(1)
    return rs.move(lat, lon, bearing, dist)


def hold(lat: float, lon: float, seconds: int, kmh: float = 0) -> None:
    for _ in range(seconds):
        rs.geo_fix(lat, lon, kmh)
        time.sleep(1)


def new_trip(before: set[str]) -> tuple[dict, list[dict]]:
    ids = sorted(rs.trip_ids() - before)
    if len(ids) != 1:
        raise SystemExit(f"expected exactly 1 new trip, got {ids}")
    summary = json.loads(rs.run_as_cat(f"files/data/trips/{ids[0]}.json"))
    rows = list(csv.DictReader(io.StringIO(rs.run_as_cat(f"files/data/trips/{ids[0]}.csv"))))
    raw_dir = OUT / "diagnostics-raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    (raw_dir / f"{ids[0]}.json").write_text(json.dumps(summary, indent=2))
    (raw_dir / f"{ids[0]}.csv").write_text(rs.run_as_cat(f"files/data/trips/{ids[0]}.csv"))
    return summary, rows


def fused_last_location() -> tuple[float, float, float, float] | None:
    """(lat, lon, accuracy_m, age_s) of the fused provider's last location, from dumpsys."""
    out = rs.adb("shell", "dumpsys", "location")
    uptime_s = float(rs.adb("shell", "cat", "/proc/uptime").split()[0])
    m = re.search(r"Location\[fused ([\d.-]+),([\d.-]+) hAcc=([\d.]+) et=\+(?:(\d+)h)?(?:(\d+)m)?(\d+)s(\d+)ms", out)
    if not m:
        return None
    lat, lon, acc, h, mi, s, ms = m.groups()
    et = int(h or 0) * 3600 + int(mi or 0) * 60 + int(s) + int(ms) / 1000
    return float(lat), float(lon), float(acc), uptime_s - et


def spike_hold() -> list[str]:
    print("D1 spike_hold: 1 km, a 3 km jump held for 5 s (> 3 s interval), 1 km. Expect 2.0 km.")
    rs.adb("shell", "am", "start", "-n", f"{rs.PKG}/.MainActivity")
    time.sleep(2)
    before = rs.trip_ids()
    lat, lon = rs.START
    rs.geo_fix(lat, lon, 0)
    rs.transition("enter", "diag_spike_hold")
    lat, lon = drive(lat, lon, 45, 1000, 60)
    hold(*rs.move(lat, lon, 135, 3000), 5, 60)
    lat, lon = drive(lat, lon, 45, 1000, 60)
    rs.transition("exit", "diag_spike_hold")
    hold(lat, lon, rs.GRACE_S + 15)
    time.sleep(5)
    s, rows = new_trip(before)
    spike = rs.move(*rs.move(*rs.START, 45, 1000), 135, 3000)
    delivered = sum(analyze.haversine_m(*spike, float(r["lat"]), float(r["lon"])) < 50 for r in rows)
    km = s["distanceM"] / 1000
    return [
        f"| D1 spike_hold | jump points delivered to app: {delivered} | rejected by speed rule: "
        f"{s['pointsRejectedSpeed']} | distance {km:.3f} km vs 2.0 km ({100 * (km - 2) / 2:+.1f}%) | "
        f"raw (unfiltered) {s['rawDistanceM'] / 1000:.3f} km |",
    ]


def last_trip_end() -> tuple[float, float] | None:
    """The app's own record of where the previous trip ended (shared preferences)."""
    xml = rs.run_as_cat(f"shared_prefs/{PREFS_FILE}.xml")
    lat = re.search(r'name="lastEndLat" value="([\d.-]+)"', xml)
    lon = re.search(r'name="lastEndLon" value="([\d.-]+)"', xml)
    return (float(lat.group(1)), float(lon.group(1))) if lat and lon else None


def bridge_row(label: str, pre: tuple[float, float], acc: float, age: float | None,
               first: dict, t_enter: float, km: float) -> str:
    bridge = analyze.haversine_m(*pre, float(first["lat"]), float(first["lon"]))
    dt = int(first["time_ms"]) / 1000 - t_enter  # time from 'enter' to first fix
    speed = bridge / max(dt, 1.0)
    ok = acc <= MAX_ACC_M and (age is None or age <= MAX_AGE_S) and speed <= MAX_SPEED_MPS
    total = km + (bridge / 1000 if ok else 0)
    return (f"| D2 bridge from {label} | point {analyze.haversine_m(*pre, *rs.START):.0f} m from true start"
            f"{'' if age is None else f', age {age:.0f} s'}, accuracy {acc:.0f} m | bridge {bridge:.0f} m, "
            f"implied {speed:.1f} m/s, passes rules: {ok} | with bridge {total:.3f} km "
            f"({100 * (total - 1.5) / 1.5:+.1f}%) |")


def start_buffer() -> list[str]:
    print("D2 start_buffer: trip A ends at the parking spot; park 30 s; trip B = city_short route.")
    rs.adb("shell", "am", "start", "-n", f"{rs.PKG}/.MainActivity")
    time.sleep(2)
    lat, lon = rs.START
    a0 = rs.move(lat, lon, 270, 800)
    rs.geo_fix(*a0, 0)
    before = rs.trip_ids()
    rs.transition("enter", "diag_start_buffer_tripA")
    drive(*a0, 90, 800, 40)                      # trip A arrives at START (the parking spot)
    rs.transition("exit", "diag_start_buffer_tripA")
    hold(lat, lon, rs.GRACE_S + 15)
    time.sleep(3)
    new_trip(before)                            # trip A saved (raw files kept), not scored
    hold(lat, lon, 30)                          # parked; nothing is requesting location now
    pre = fused_last_location()
    park = last_trip_end()

    before = rs.trip_ids()
    rs.transition("enter", "diag_start_buffer")
    t_enter = time.time()
    p1 = drive(lat, lon, 90, 600, 40)
    hold(*p1, 45)
    p2 = drive(*p1, 0, 500, 50)
    p3 = drive(*p2, 90, 400, 40)
    rs.transition("exit", "diag_start_buffer")
    hold(*p3, rs.GRACE_S + 15)
    time.sleep(5)
    s, rows = new_trip(before)
    km = s["distanceM"] / 1000
    first = rows[0]
    lines = [f"| D2 recorded as today | {km:.3f} km vs 1.5 km ({100 * (km - 1.5) / 1.5:+.1f}%) | first fix "
             f"{s['firstFixAt'] - s['enterEventAt']} ms after 'enter' | startGapM {s.get('startGapM')} |"]
    if pre:
        lines.append(bridge_row("system last-known fused fix", pre[:2], pre[2], pre[3], first, t_enter, km))
    else:
        lines.append("| D2 system last-known fused fix | none available |")
    if park:
        lines.append(bridge_row("previous trip end (app prefs)", park, 5.0, None, first, t_enter, km))
    else:
        lines.append("| D2 previous trip end | none stored |")
    return lines


def main() -> None:
    names = sys.argv[1:] or ["spike_hold", "start_buffer"]
    rs.preflight()
    print("EMULATOR DIAGNOSTICS: software behaviour only, not real-world GPS or battery evidence.")
    lines: list[str] = []
    for n in names:
        lines += {"spike_hold": spike_hold, "start_buffer": start_buffer}[n]()
        print("\n".join(lines[-2:]))
    OUT.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    (OUT / f"diagnostics-{stamp}.md").write_text(
        f"# Diagnostics {stamp} (UTC), emulator only\n\n" + "\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
