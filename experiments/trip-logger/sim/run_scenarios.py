#!/usr/bin/env python3
"""Simulated GPS trips for the Trip Logger, run against an Android EMULATOR.

    python3 sim/run_scenarios.py --list
    python3 sim/run_scenarios.py                    # all scenarios (~25 min, real time)
    python3 sim/run_scenarios.py city_short tunnel  # selected scenarios

What this DOES test: the software pipeline. A (faked) IN_VEHICLE event starts the foreground
service, GPS points are recorded, the distance filter rejects jumps, the 2-minute grace period
joins stop-and-go, and the summary is written.

What this does NOT test: real GPS accuracy, battery use, whether Google's Activity Recognition
detects driving, or whether a phone maker's battery manager kills the app. Emulator GPS points are
perfect (we send them), the battery is fake, and activity recognition is faked with an adb
broadcast. Those questions are answered ONLY by the real-phone experiment.

Routes are synthetic straight-line legs near Dubai, not real roads.
Requires: a running emulator, the trip-logger DEBUG build installed, location + notification
permissions granted (see sim/README.md). Standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
import subprocess
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

PKG = "com.autosphere.triplogger"
ADB = os.environ.get("ADB", str(Path.home() / "Android/Sdk/platform-tools/adb"))
EARTH_R = 6_371_008.8
START = (25.0800, 55.1400)  # lat, lon: synthetic start point near Dubai Marina
GRACE_S = 120  # must match TripRecorderService.EXIT_GRACE_MS
KMH_TO_KNOTS = 1 / 1.852  # emulator "geo fix" velocity is in knots


# ---------------------------------------------------------------- geometry

def move(lat: float, lon: float, bearing_deg: float, dist_m: float) -> tuple[float, float]:
    """Point reached from (lat, lon) after dist_m along bearing (spherical earth)."""
    d, b = dist_m / EARTH_R, math.radians(bearing_deg)
    p1, l1 = math.radians(lat), math.radians(lon)
    p2 = math.asin(math.sin(p1) * math.cos(d) + math.cos(p1) * math.sin(d) * math.cos(b))
    l2 = l1 + math.atan2(math.sin(b) * math.sin(d) * math.cos(p1), math.cos(d) - math.sin(p1) * math.sin(p2))
    return math.degrees(p2), math.degrees(l2)


# ---------------------------------------------------------------- scenario steps

@dataclass
class Scenario:
    name: str
    purpose: str
    steps: list[tuple]
    expect_km: float
    tolerance_pct: float = 3.0
    extra_checks: list[str] = field(default_factory=list)  # names of checks in check_extra()
    expect_trips: int = 1


SCENARIOS = [
    Scenario("city_short", "short city trip with a 45 s red light; trip must end 2 min after exit",
             [("enter",), ("drive", 90, 600, 40), ("stop", 45), ("drive", 0, 500, 50),
              ("drive", 90, 400, 40), ("exit",), ("stop", GRACE_S + 15)], expect_km=1.5),
    Scenario("highway", "8 km at 120 km/h (E11-like speed)",
             [("enter",), ("drive", 225, 8000, 120), ("exit",), ("stop", GRACE_S + 15)], expect_km=8.0),
    Scenario("gps_spike", "one GPS point jumps 3 km away; must be rejected by the speed rule",
             [("enter",), ("drive", 45, 1000, 60), ("spike", 3000), ("drive", 45, 1000, 60),
              ("exit",), ("stop", GRACE_S + 15)], expect_km=2.0, extra_checks=["spike_rejected"]),
    Scenario("tunnel", "no GPS for 1.2 km (tunnel/underpass); distance must be bridged",
             [("enter",), ("drive", 0, 1000, 80), ("tunnel", 0, 1200, 80), ("drive", 0, 1000, 80),
              ("exit",), ("stop", GRACE_S + 15)], expect_km=3.2, tolerance_pct=5.0),
    Scenario("stop_and_go", "driving stops, 'exit' fires, driving resumes within 2 min: ONE trip",
             [("enter",), ("drive", 90, 800, 30), ("exit",), ("stop", 60), ("enter",),
              ("drive", 90, 800, 30), ("exit",), ("stop", GRACE_S + 15)], expect_km=1.6,
             extra_checks=["resumed_within_grace"]),
    Scenario("parked_drift", "false 'in vehicle' while parked; GPS drifts +-15 m. Should be ~0 km",
             [("enter",), ("jitter", 180, 15), ("exit",), ("stop", GRACE_S + 15)], expect_km=0.0,
             extra_checks=["near_zero"]),
]


# ---------------------------------------------------------------- adb helpers

def adb(*args: str, check: bool = True) -> str:
    r = subprocess.run([ADB, *args], capture_output=True, text=True, timeout=60)
    if check and r.returncode != 0:
        raise RuntimeError(f"adb {' '.join(args)} failed: {r.stderr.strip() or r.stdout.strip()}")
    return r.stdout


def geo_fix(lat: float, lon: float, speed_kmh: float) -> None:
    adb("emu", "geo", "fix", f"{lon:.7f}", f"{lat:.7f}", "10", "12", f"{speed_kmh * KMH_TO_KNOTS:.2f}")


def transition(kind: str, scenario: str) -> None:
    adb("shell", "am", "broadcast", "-a", f"{PKG}.SIM_TRANSITION", "-p", PKG,
        "--es", "transition", kind, "--es", "scenario", scenario)


def run_as_cat(path: str) -> str:
    return adb("exec-out", "run-as", PKG, "cat", path, check=False)


def trip_ids() -> set[str]:
    out = adb("exec-out", "run-as", PKG, "ls", "files/data/trips", check=False)
    return {n[:-5] for n in out.split() if n.endswith(".json")}


def events_since(t_ms: int) -> list[dict]:
    rows = []
    for line in run_as_cat("files/data/events.jsonl").splitlines():
        try:
            e = json.loads(line)
        except json.JSONDecodeError:
            continue
        if e.get("t", 0) >= t_ms:
            rows.append(e)
    return rows


def preflight() -> None:
    devices = [ln for ln in adb("devices").splitlines()[1:] if ln.strip().endswith("device")]
    if not any(d.startswith("emulator-") for d in devices):
        sys.exit("No emulator found (adb devices). This script only runs on an emulator.")
    if PKG not in adb("shell", "pm", "list", "packages", PKG):
        sys.exit(f"{PKG} is not installed. Install the DEBUG build first.")
    if "SimTransitionReceiver" not in adb("shell", "dumpsys", "package", PKG):
        sys.exit("Installed build has no SimTransitionReceiver: install the DEBUG build.")
    perms = adb("shell", "dumpsys", "package", PKG)
    if "ACCESS_FINE_LOCATION: granted=true" not in perms:
        sys.exit("Location permission not granted. See sim/README.md (pm grant commands).")


# ---------------------------------------------------------------- runner

def play(sc: Scenario) -> None:
    lat, lon = START
    geo_fix(lat, lon, 0)
    for step in sc.steps:
        kind = step[0]
        if kind in ("enter", "exit"):
            transition(kind, sc.name)
            print(f"   {kind}")
        elif kind == "stop":
            for _ in range(int(step[1])):
                geo_fix(lat, lon, 0)
                time.sleep(1)
        elif kind in ("drive", "tunnel"):
            _, bearing, dist, kmh = step
            mps = kmh / 3.6
            n = max(1, round(dist / mps))
            for i in range(1, n + 1):
                p = move(lat, lon, bearing, dist * i / n)
                if kind == "drive":
                    geo_fix(*p, kmh)
                time.sleep(1)
            lat, lon = move(lat, lon, bearing, dist)
        elif kind == "spike":
            geo_fix(*move(lat, lon, 135, step[1]), 60)
            time.sleep(1)
        elif kind == "jitter":
            _, seconds, radius = step
            rnd = random.Random(42)
            for _ in range(int(seconds)):
                geo_fix(*move(lat, lon, rnd.uniform(0, 360), rnd.uniform(0, radius)), 0)
                time.sleep(1)


def check_extra(name: str, summary: dict, events: list[dict]) -> tuple[bool, str]:
    if name == "spike_rejected":
        n = summary.get("pointsRejectedSpeed", 0)
        return n >= 1, f"rejected by speed rule: {n}"
    if name == "resumed_within_grace":
        ok = any(e["type"] == "trip_resumed_within_grace" for e in events)
        return ok, "trip_resumed_within_grace logged" if ok else "no resume event"
    if name == "near_zero":
        m = summary.get("distanceM", 0)
        return m < 50, f"{m:.0f} m recorded while parked (limit 50 m)"
    raise ValueError(name)


def run(sc: Scenario) -> dict:
    print(f"\n== {sc.name}: {sc.purpose}")
    adb("shell", "am", "start", "-n", f"{PKG}/.MainActivity")  # app in foreground (see README)
    time.sleep(2)
    before, t0 = trip_ids(), int(time.time() * 1000)
    play(sc)
    time.sleep(5)
    new = sorted(trip_ids() - before)
    events = events_since(t0)
    problems = [e for e in events if e["type"] in (
        "foreground_start_blocked", "foreground_start_failed", "trip_start_failed",
        "location_request_failed", "service_destroyed_during_trip")]
    res = {"scenario": sc.name, "expected_km": sc.expect_km, "trips": len(new), "checks": [], "ok": True}
    if problems:
        res["checks"].append((False, "problem events: " + ", ".join(sorted({p["type"] for p in problems}))))
    if len(new) != sc.expect_trips:
        res["checks"].append((False, f"{len(new)} trip(s) recorded, expected {sc.expect_trips}"))
    if new:
        summary = json.loads(run_as_cat(f"files/data/trips/{new[-1]}.json") or "{}")
        km = summary.get("distanceM", 0) / 1000
        res.update(recorded_km=round(km, 3), points=summary.get("pointsAccepted"),
                   end_reason=summary.get("endReason"))
        if sc.expect_km > 0:
            err = 100 * (km - sc.expect_km) / sc.expect_km
            res["checks"].append((abs(err) <= sc.tolerance_pct,
                                  f"distance {km:.3f} km vs {sc.expect_km} km ({err:+.1f}%, limit ±{sc.tolerance_pct}%)"))
        if summary.get("endReason") != "vehicle_exit":
            res["checks"].append((False, f"ended by {summary.get('endReason')}, expected vehicle_exit"))
        for name in sc.extra_checks:
            res["checks"].append(check_extra(name, summary, events))
    res["ok"] = all(ok for ok, _ in res["checks"]) and bool(res["checks"])
    for ok, msg in res["checks"]:
        print(f"   {'PASS' if ok else 'FAIL'}  {msg}")
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*", help="scenario names (default: all)")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.list:
        for s in SCENARIOS:
            print(f"{s.name:14} {s.purpose}")
        return
    chosen = [s for s in SCENARIOS if not a.names or s.name in a.names]
    unknown = set(a.names) - {s.name for s in SCENARIOS}
    if unknown:
        sys.exit(f"unknown scenario(s): {', '.join(sorted(unknown))}")
    preflight()
    print("EMULATOR SIMULATION: tests the software pipeline only. NOT evidence of real GPS "
          "accuracy, battery use or driving-detection reliability.")
    results = [run(s) for s in chosen]

    out = Path(__file__).parent / "results"
    out.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = [f"# Emulator simulation {stamp} (UTC)", "",
             "> Software-pipeline test only. Not evidence of real GPS accuracy, battery use or",
             "> driving-detection reliability.", "",
             "| Scenario | Result | Expected km | Recorded km | Notes |", "|---|---|---|---|---|"]
    for r in results:
        notes = "; ".join(m for _, m in r["checks"])
        lines.append(f"| {r['scenario']} | {'PASS' if r['ok'] else 'FAIL'} | {r['expected_km']} | "
                     f"{r.get('recorded_km', '-')} | {notes} |")
    (out / f"{stamp}.md").write_text("\n".join(lines) + "\n")
    print(f"\n{sum(r['ok'] for r in results)}/{len(results)} scenarios passed. Report: {out / (stamp + '.md')}")
    sys.exit(0 if all(r["ok"] for r in results) else 1)


if __name__ == "__main__":
    main()
