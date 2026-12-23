"""Run with: python3 -m unittest discover -s experiments/trip-logger/analysis/tests"""

import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import analyze  # noqa: E402

H = 3_600_000


def _csv(points):
    rows = ["time_ms,lat,lon,accuracy_m,speed_mps"] + [f"{t},{lat},55.27,{acc}," for t, lat, acc in points]
    return "\n".join(rows) + "\n"


def _trip(trip_id, start, km_points, label_source="activity_recognition", charging=False):
    summary = {
        "id": trip_id, "source": label_source, "endReason": "vehicle_exit",
        "startedAt": start, "endedAt": start + H, "enterEventAt": start, "firstFixAt": start + 20_000,
        "distanceM": 0, "startGapM": 150.0, "batteryStart": 80, "batteryEnd": 76,
        "chargingDuringTrip": charging, "bluetoothDevices": ["CAR-MULTIMEDIA"],
        "device": {"manufacturer": "Google", "model": "Pixel", "sdkInt": 35},
    }
    return summary, _csv(km_points)


class AnalyzeTest(unittest.TestCase):
    def make_zip(self, entries):
        tmp = Path(tempfile.mkdtemp()) / "phone.zip"
        with zipfile.ZipFile(tmp, "w") as z:
            for name, content in entries.items():
                z.writestr(name, content)
        return tmp

    def test_filter_matches_kotlin_rules(self):
        pts = [{"time_ms": i * 5000, "lat": 25 + i * 0.001, "lon": 55.27, "accuracy_m": 5} for i in range(11)]
        pts.insert(3, {"time_ms": 12_000, "lat": 26.0, "lon": 55.27, "accuracy_m": 5})  # jump
        pts.insert(5, {"time_ms": 17_000, "lat": 25.5, "lon": 55.27, "accuracy_m": 90})  # inaccurate
        self.assertAlmostEqual(analyze.filtered_distance_m(pts, analyze.FilterSettings()), 1112, delta=15)

    def test_report_end_to_end(self):
        t0 = 1_700_000_000_000
        mine, mine_csv = _trip("a", t0 + 1000, [(t0 + 1000 + i * 5000, 25 + i * 0.001, 5) for i in range(91)])  # ~10 km
        taxi, taxi_csv = _trip("b", t0 + 2 * H, [(t0 + 2 * H + i * 5000, 25 + i * 0.001, 5) for i in range(10)])
        zp = self.make_zip({
            "trips/a.json": json.dumps(mine), "trips/a.csv": mine_csv,
            "trips/b.json": json.dumps(taxi), "trips/b.csv": taxi_csv,
            "trips/c.csv": "time_ms,lat,lon,accuracy_m,speed_mps\n",  # killed mid-trip
            "labels.jsonl": '{"tripId":"a","label":"my_car"}\n{"tripId":"b","label":"taxi_or_ride_hailing"}\n',
            "odometer.jsonl": f'{{"t":{t0},"km":1000}}\n{{"t":{t0 + 10 * H},"km":1010}}\n',
            "events.jsonl": '{"t":1,"type":"foreground_start_blocked"}\n',
        })
        text = "\n".join(analyze.report(analyze.load(zp, analyze.FilterSettings())))
        self.assertIn("false detections: 1 (50% of labelled)", text)
        self.assertIn("actual 10 km, recorded 10.0 km, error +0.1%", text)
        self.assertIn("interrupted trips (app killed mid-trip): 1", text)
        self.assertIn("foreground_start_blocked: 1", text)
        self.assertIn("median 4.0%/h", text)


if __name__ == "__main__":
    unittest.main()


class SimulatedTripsTest(unittest.TestCase):
    def test_simulated_trips_are_ignored(self):
        t0 = 1_700_000_000_000
        sim, sim_csv = _trip("s", t0, [(t0 + i * 5000, 25 + i * 0.001, 5) for i in range(10)], "simulated_ar")
        tmp = Path(tempfile.mkdtemp()) / "emu.zip"
        with zipfile.ZipFile(tmp, "w") as z:
            z.writestr("trips/s.json", json.dumps(sim))
            z.writestr("trips/s.csv", sim_csv)
            z.writestr("events.jsonl", '{"t":1,"type":"transition","simulated":true}\n')
        data = analyze.load(tmp, analyze.FilterSettings())
        self.assertEqual(data.trips, [])
        self.assertEqual(data.events, [])
        self.assertIn("ignored 1 simulated", "\n".join(analyze.report(data)))
