#!/usr/bin/env python3
"""Analyse Trip Logger exports against the spike's pass criteria (docs/trip-detection.md).

Usage:
    python3 analyze.py export1.zip [export2.zip ...]     # one zip per phone
    python3 analyze.py --max-accuracy 25 --min-step 8 export.zip   # try other filter settings

Standard library only. Raw GPS points are re-filtered here, so filter settings can be
tuned without re-driving.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import statistics
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

EARTH_RADIUS_M = 6_371_008.8
MY_CAR = "my_car"
FALSE_LABELS = {"other_car_passenger", "taxi_or_ride_hailing", "public_transport", "passenger", "not_in_vehicle"}


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(h))


@dataclass
class FilterSettings:
    max_accuracy_m: float = 30.0
    max_speed_mps: float = 70.0
    min_step_m: float = 5.0


def filtered_distance_m(points: list[dict[str, float]], s: FilterSettings) -> float:
    """Same rules as DistanceFilter.kt."""
    anchor: dict[str, float] | None = None
    total = 0.0
    for p in points:
        if p["accuracy_m"] > s.max_accuracy_m:
            continue
        if anchor is None:
            anchor = p
            continue
        d = haversine_m(anchor["lat"], anchor["lon"], p["lat"], p["lon"])
        dt = (p["time_ms"] - anchor["time_ms"]) / 1000
        if dt <= 0 or d / dt > s.max_speed_mps or d < s.min_step_m:
            continue
        total += d
        anchor = p
    return total


@dataclass
class PhoneData:
    name: str
    trips: list[dict] = field(default_factory=list)
    interrupted: list[str] = field(default_factory=list)  # CSV without summary = app was killed
    events: list[dict] = field(default_factory=list)
    odometer: list[dict] = field(default_factory=list)
    labels: dict[str, str] = field(default_factory=dict)
    simulated_skipped: int = 0  # emulator test trips; never part of real-phone results


def _jsonl(text: str) -> list[dict]:
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def load(zip_path: Path, settings: FilterSettings) -> PhoneData:
    data = PhoneData(zip_path.stem)
    with zipfile.ZipFile(zip_path) as z:
        names = set(z.namelist())
        read = lambda n: z.read(n).decode() if n in names else ""  # noqa: E731
        data.events = [e for e in _jsonl(read("events.jsonl")) if not e.get("simulated")]
        data.odometer = sorted(_jsonl(read("odometer.jsonl")), key=lambda o: o["t"])
        for row in _jsonl(read("labels.jsonl")):
            data.labels[row["tripId"]] = row["label"]
        for n in sorted(names):
            if not (n.startswith("trips/") and n.endswith(".csv")):
                continue
            trip_id = n[len("trips/") : -len(".csv")]
            summary_name = f"trips/{trip_id}.json"
            if summary_name not in names:
                data.interrupted.append(trip_id)
                continue
            summary = json.loads(read(summary_name))
            if str(summary.get("source", "")).startswith("simulated"):
                data.simulated_skipped += 1
                continue
            points = [
                {k: float(v) for k, v in row.items() if v != ""}
                for row in csv.DictReader(io.StringIO(read(n)))
            ]
            summary["refilteredM"] = filtered_distance_m(points, settings)
            summary["label"] = data.labels.get(trip_id)
            data.trips.append(summary)
    return data


def pct(n: int, d: int) -> str:
    return f"{100 * n / d:.0f}%" if d else "n/a"


def report(d: PhoneData) -> list[str]:
    out = [f"=== {d.name}"]
    if d.simulated_skipped:
        out.append(f"note: ignored {d.simulated_skipped} simulated (emulator) trip(s)")
    device = d.trips[0]["device"] if d.trips else {}
    if device:
        out.append(f"device: {device.get('manufacturer')} {device.get('model')} (API {device.get('sdkInt')})")

    auto = [t for t in d.trips if t["source"] == "activity_recognition"]
    labelled = [t for t in auto if t["label"]]
    mine = [t for t in labelled if t["label"] == MY_CAR]
    false = [t for t in labelled if t["label"] in FALSE_LABELS]
    out.append(f"auto-detected trips: {len(auto)} (labelled {len(labelled)}, unlabelled {len(auto) - len(labelled)})")
    out.append(f"  my car: {len(mine)}   false detections: {len(false)} ({pct(len(false), len(labelled))} of labelled)")
    for label in sorted({t['label'] for t in false}):
        out.append(f"    {label}: {sum(1 for t in false if t['label'] == label)}")

    # Detection latency proxies
    first_fix = [(t["firstFixAt"] - t["enterEventAt"]) / 1000 for t in auto if t.get("firstFixAt")]
    if first_fix:
        out.append(f"first GPS fix after detection: median {statistics.median(first_fix):.0f} s")
    gaps = [t["startGapM"] for t in mine if t.get("startGapM") is not None]
    if gaps:
        out.append(
            f"start gap (distance driven before recording began): median {statistics.median(gaps):.0f} m, "
            f"max {max(gaps):.0f} m, >2 km (likely missed drive): {sum(1 for g in gaps if g > 2000)}"
        )
    delays = [e["deliveryDelayMs"] / 1000 for e in d.events if e["type"] == "transition" and e.get("activity") == "in_vehicle" and e.get("transition") == "enter"]
    if delays:
        out.append(f"IN_VEHICLE event delivery delay: median {statistics.median(delays):.0f} s")

    # Distance accuracy vs odometer
    out.append("odometer comparison (my-car trips between consecutive readings):")
    if len(d.odometer) < 2:
        out.append("  need at least 2 odometer readings")
    for a, b in zip(d.odometer, d.odometer[1:]):
        actual = b["km"] - a["km"]
        window = [t for t in mine if a["t"] <= t["startedAt"] < b["t"]]
        unl = [t for t in auto if not t["label"] and a["t"] <= t["startedAt"] < b["t"]]
        est = sum(t["refilteredM"] for t in window) / 1000
        err = f"{100 * (est - actual) / actual:+.1f}%" if actual > 0 else "n/a"
        note = f" ({len(unl)} unlabelled trips ignored)" if unl else ""
        out.append(f"  {a['km']} → {b['km']}: actual {actual} km, recorded {est:.1f} km, error {err}{note}")

    # Battery (only trips without charging are valid)
    drains = []
    for t in mine:
        hours = (t["endedAt"] - t["startedAt"]) / 3_600_000
        if not t["chargingDuringTrip"] and hours >= 0.25 and t["batteryStart"] >= 0:
            drains.append((t["batteryStart"] - t["batteryEnd"]) / hours)
    out.append(
        f"battery per hour of driving (not charging, ≥15 min trips): median {statistics.median(drains):.1f}%/h (n={len(drains)})"
        if drains else "battery: no valid trips (all charging or too short)"
    )
    charging = sum(1 for t in mine if t["chargingDuringTrip"])
    if charging:
        out.append(f"  {charging} trips excluded: phone was charging")

    # Reliability
    kinds = ["foreground_start_failed", "foreground_start_blocked", "service_destroyed_during_trip", "service_restarted_by_system", "location_request_failed", "monitoring_start_failed"]
    problems = {k: sum(1 for e in d.events if e["type"] == k) for k in kinds}
    out.append(f"interrupted trips (app killed mid-trip): {len(d.interrupted)}")
    for k, v in problems.items():
        if v:
            out.append(f"  ⚠ {k}: {v}")

    bt = [t for t in mine if t["bluetoothDevices"]]
    out.append(f"bluetooth device seen on my-car trips: {pct(len(bt), len(mine))}")
    bt_false = [t for t in false if t["bluetoothDevices"]]
    if bt_false:
        out.append(f"  bluetooth also connected on {len(bt_false)} false trips (Bluetooth is only a hint)")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("exports", nargs="+", type=Path)
    ap.add_argument("--max-accuracy", type=float, default=30.0)
    ap.add_argument("--max-speed", type=float, default=70.0)
    ap.add_argument("--min-step", type=float, default=5.0)
    args = ap.parse_args()
    settings = FilterSettings(args.max_accuracy, args.max_speed, args.min_step)
    for path in args.exports:
        print("\n".join(report(load(path, settings))), end="\n\n")


if __name__ == "__main__":
    main()
