#!/usr/bin/env python3
"""AutoSphere smoke test on an Android EMULATOR (standard library + adb only).

Before running it:
  1. An emulator is running and the AutoSphere debug build (x86_64) is installed.
  2. The backend is up:           make up            (http://localhost:8000)
  3. The JS dev server is running: cd mobile && npm start   (port 8081)

  python3 mobile/scripts/emulator_smoke.py
  python3 mobile/scripts/emulator_smoke.py --backend-down-test   # also checks the error state

It opens the app, visits all five tabs, checks the key text on each one, checks that Profile
shows CONNECTED, records what the Kotlin module reports, looks for crashes, and saves a
screenshot of every tab to mobile/.smoke-results/ (git-ignored).
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from urllib.parse import quote

PKG = "com.autosphere.app"
ADB = os.environ.get("ADB", str(Path.home() / "Android/Sdk/platform-tools/adb"))
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "mobile/.smoke-results"
COMPOSE = ["docker", "compose", "-f", str(ROOT / "infra/docker-compose.yml"), "--env-file", str(ROOT / "infra/.env")]

TABS = [  # tab label, texts that must appear on that screen
    ("Home", ["Add your first car", "Toyota Land Cruiser"]),
    ("My Cars", ["No cars yet"]),
    ("Add", ["Odometer reading", "Expense", "Reminder"]),
    ("Service", ["No service records yet"]),
    ("Profile", ["Server connection", "Mileage tracking on this phone"]),
]

results: list[tuple[bool, str]] = []


def record(ok: bool, msg: str) -> None:
    results.append((ok, msg))
    print(f"  {'PASS' if ok else 'FAIL'}  {msg}")


def adb(*args: str, check: bool = True) -> str:
    r = subprocess.run([ADB, *args], capture_output=True, text=True, timeout=60)
    if check and r.returncode != 0:
        raise RuntimeError(f"adb {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout


def http_ok(url: str, needle: str) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=5) as r:  # noqa: S310 (local dev URLs only)
            return needle in r.read().decode()
    except OSError:
        return False


def screen_nodes() -> list[dict]:
    xml = ""
    for _ in range(3):  # uiautomator sometimes fails while the screen is animating
        xml = adb("exec-out", "uiautomator", "dump", "/dev/tty", check=False)
        if "<hierarchy" in xml:
            break
        time.sleep(1)
    nodes = []
    for m in re.finditer(r'<node [^>]*?text="([^"]*)"[^>]*?content-desc="([^"]*)"[^>]*?bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', xml):
        text, desc, x1, y1, x2, y2 = m.groups()
        nodes.append({"text": text, "desc": desc, "x": (int(x1) + int(x2)) // 2, "y": (int(y1) + int(y2)) // 2})
    return nodes


def all_text(nodes: list[dict]) -> str:
    return "\n".join(n["text"] + "\n" + n["desc"] for n in nodes)


def wait_for(texts: list[str], timeout_s: float) -> tuple[bool, str]:
    deadline, seen = time.time() + timeout_s, ""
    while time.time() < deadline:
        seen = all_text(screen_nodes())
        if all(t in seen for t in texts):
            return True, seen
        time.sleep(1)
    return False, seen


def tap_tab(label: str) -> bool:
    nodes = screen_nodes()
    # React Navigation gives each tab button an accessibility label starting with the tab title.
    cands = [n for n in nodes if n["desc"].startswith(label + ",") or n["desc"] == label] or \
            [n for n in nodes if n["text"] == label]
    if not cands:
        return False
    tab = max(cands, key=lambda n: n["y"])  # the bottom-most match is the tab bar
    adb("shell", "input", "tap", str(tab["x"]), str(tab["y"]))
    return True


def screenshot(name: str) -> None:
    """Saves a PNG and the UI hierarchy. On the google_atd image the PNG comes out blank
    (the image does not composite the screen), so the XML hierarchy is the reliable evidence."""
    png = subprocess.run([ADB, "exec-out", "screencap", "-p"], capture_output=True, timeout=60).stdout
    (OUT / f"{name}.png").write_bytes(png)
    (OUT / f"{name}.xml").write_text(adb("exec-out", "uiautomator", "dump", "/dev/tty", check=False))


def dismiss_dev_client_menu() -> None:
    """The dev client opens its developer menu on first launch: close it (debug builds only)."""
    for _ in range(10):
        nodes = screen_nodes()
        if any("This is the developer menu" in n["text"] for n in nodes):
            cont = [n for n in nodes if n["text"] == "Continue"]
            if cont:
                adb("shell", "input", "tap", str(cont[0]["x"]), str(cont[0]["y"]))
                time.sleep(1)
        if any(n["text"] == "Toggle element inspector" for n in screen_nodes()):
            adb("shell", "input", "keyevent", "4")  # Back closes the menu
            time.sleep(1)
            return
        if any(n["text"] == "Add your first car" for n in nodes):
            return
        time.sleep(2)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend-down-test", action="store_true",
                    help="stop the backend container, expect NOT CONNECTED, then start it again")
    args = ap.parse_args()
    OUT.mkdir(exist_ok=True)

    print("Preflight")
    devices = adb("devices")
    if not re.search(r"^emulator-\d+\s+device$", devices, re.M):
        sys.exit("No emulator in `adb devices`.")
    if PKG not in adb("shell", "pm", "list", "packages", PKG):
        sys.exit(f"{PKG} not installed.")
    record(http_ok("http://localhost:8000/health/ready", '"ok"'), "backend /health/ready on the host")
    if not http_ok("http://localhost:8081/status", "packager-status:running"):
        sys.exit("JS dev server not running on :8081 (cd mobile && npm start).")

    print("Launch")
    adb("logcat", "-c", check=False)
    adb("shell", "am", "force-stop", PKG)
    url = quote("http://10.0.2.2:8081", safe="")
    adb("shell", "am", "start", "-a", "android.intent.action.VIEW",
        "-d", f"autosphere://expo-development-client/?url={url}", PKG)
    wait_for(["AutoSphere"], timeout_s=180)  # first bundle is slow
    dismiss_dev_client_menu()
    ok, _ = wait_for(["AutoSphere", "Add your first car"], timeout_s=60)
    record(ok, "app launched and Home rendered")
    if not ok:
        screenshot("launch-failed")
        finish()

    print("Tabs")
    for label, texts in TABS:
        if not tap_tab(label):
            record(False, f"tab button '{label}' not found")
            continue
        ok, seen = wait_for(texts, timeout_s=10)
        missing = [t for t in texts if t not in seen]
        record(ok, f"{label}: " + ("all expected text shown" if ok else f"missing {missing}"))
        screenshot(label.lower().replace(" ", "-"))

    print("Backend connection (Profile tab)")
    ok, seen = wait_for(["CONNECTED"], timeout_s=15)
    record(ok and "NOT CONNECTED" not in seen, "Profile shows CONNECTED")
    mode = "AUTOMATIC POSSIBLE" if "AUTOMATIC POSSIBLE" in seen else "MANUAL ONLY" if "MANUAL ONLY" in seen else None
    record(mode is not None, f"Kotlin module answered: tracking mode = {mode}")
    caps = [ln for ln in seen.splitlines() if re.search(r"Android|Google Play|API", ln)]
    if caps:
        print("     device info shown:", " | ".join(dict.fromkeys(caps)))
    screenshot("profile-connected")

    if args.backend_down_test:
        print("Error state (backend stopped)")
        subprocess.run([*COMPOSE, "stop", "backend"], check=True, capture_output=True)
        try:
            tap = [n for n in screen_nodes() if n["text"] == "Check again"]
            if tap:
                adb("shell", "input", "tap", str(tap[0]["x"]), str(tap[0]["y"]))
            ok, _ = wait_for(["NOT CONNECTED"], timeout_s=20)
            record(ok, "Profile shows NOT CONNECTED when the backend is down")
            screenshot("profile-backend-down")
        finally:
            subprocess.run([*COMPOSE, "start", "backend"], check=True, capture_output=True)

    print("Stability")
    crashes = adb("logcat", "-d", "-b", "crash", check=False)
    record(PKG not in crashes, "no crash in logcat crash buffer")
    record(bool(adb("shell", "pidof", PKG, check=False).strip()), "app process still alive")
    finish()


def finish() -> None:
    passed = sum(ok for ok, _ in results)
    print(f"\n{passed}/{len(results)} checks passed. Screenshots: {OUT}")
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    main()
