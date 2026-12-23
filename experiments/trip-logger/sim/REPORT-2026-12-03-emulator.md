# Emulator test report: 3 Dec 2026

> **Scope:** Android emulator only (API 34 `google_atd` x86_64, software GPU). Emulator GPS
> points are perfect because the scripts send them, the battery is simulated, and "in vehicle"
> is faked with an adb broadcast. **None of this is evidence of real GPS accuracy, battery use or
> driving-detection reliability.** The real-phone experiment (`docs/trip-detection.md`) is still
> pending. No production tracking logic was changed during these tests.

Raw evidence (read-only): `sim/results/run1-raw/` (six trips, events, console),
`sim/results/20261203T000341Z.md` (original table), `sim/results/diagnostics-raw/`,
`sim/results/diagnostics-20261203T003119Z.md`.

## 1. AutoSphere app smoke test: 12/12 PASS

| Check | Result |
|---|---|
| App installs (x86_64 debug build) and launches through the dev client | PASS |
| Home, My Cars, Add, Service, Profile: each tab opens and shows its expected text | PASS (5/5) |
| Profile: backend connection | PASS: CONNECTED |
| Kotlin `drive-detect` module answers on device | PASS: "AUTOMATIC POSSIBLE", API 34, Google Play Services: yes |
| Backend container stopped | PASS: "NOT CONNECTED · Cannot reach the AutoSphere server." |
| Backend restarted, then "Check again" | PASS: CONNECTED again (4.8 s) |
| Database stopped (backend up) | PASS, but **the message is "Request failed (503)"**, which is not user-friendly (fix F6) |
| Database restarted | PASS: recovers |
| No crash in logcat, process alive | PASS |

Test-harness problems found and fixed (these were problems in the test scripts, not the app):
- the dev client shows a developer-menu introduction on first launch, so the script now closes it;
- screenshots are blank on the `google_atd` image, so the UI hierarchy XML is saved as evidence instead;
- the emulator was terminated twice because it was started as a detached child of a short-lived
  shell. It now runs as a managed background process.

## 2. Six original GPS scenarios: 3 PASS / 3 FAIL (results unchanged)

| Scenario | Result | Expected | Recorded | Error | Lost before 1st fix | Error after 1st fix |
|---|---|---|---|---|---|---|
| city_short | **FAIL** | 1.500 km | 1.443 km | −3.8 % (limit ±3 %) | 55.4 m (4.0 s) | −0.13 % |
| highway | PASS | 8.000 km | 7.899 km | −1.3 % | 133.4 m (3.9 s) | +0.41 % |
| gps_spike | **FAIL** | 2.000 km | 1.934 km | −3.3 %; 0 points rejected | 66.5 m (3.9 s) | +0.02 % |
| tunnel | PASS | 3.200 km | 3.089 km | −3.5 % (limit ±5 %) | 111.0 m (4.1 s) | +0.02 % |
| stop_and_go | PASS | 1.600 km | 1.567 km | −2.1 %; one trip, resume logged | 33.2 m (3.6 s) | +0.02 % |
| parked_drift | **FAIL** | ≈ 0 km | **0.563 km** | limit 50 m | — | — |

All trips started and ended correctly: `vehicle_exit` after the 2-minute grace period. There
were no blocked or failed foreground-service starts, and no service kills.

### Failure causes

**city_short (−3.8 %).** The whole error is distance driven before the first GPS fix. Fused
Location delivered the first point 4.0 s after the "in vehicle" event, about one 3 s interval plus
the GPS provider waking up. At 50 km/h that is 55.4 m. After the first fix the filter was within
0.13 % of the true route. The 3 % threshold was left as it was.

**gps_spike (−3.3 % and 0 rejections).** There were two separate causes:
1. *Test design flaw:* the jump lasted 1 s, but the app receives one point every 3 s, so the
   jump point was never delivered (the closest recorded point was 3,000 m from it). The spike
   rule was **not exercised**, which makes this result inconclusive rather than a filter bug.
2. The distance error is the same start loss as above (66.5 m).

**parked_drift (563 m while parked).** This is a real weakness in the filter. With ±15 m of
position wander every second, most steps between 3 s samples are longer than the 5 m minimum
step, so they are counted as driving: about **190 m per minute** of false distance.
A second problem: Fused Location *derived* speeds from the wander (median 1.19 m/s, 37 % of
points ≥ 2 m/s). The service treats ≥ 2 m/s as "moving", so a false trip while parked would
**never end through the 10-minute no-movement rule**, only through an exit event or the 4-hour
limit.

**tunnel (PASS, but weaker than it looks).** The emulator does not simulate losing the signal:
it keeps reporting the last position during the "tunnel". The filter then saw a 1.2 km step
over 54 s (22 m/s), accepted it, and bridged it correctly as a straight line. A real tunnel
gives no fixes or poor ones, and the road may curve, so this needs a real phone.

## 3. GPS distance accuracy (emulator, perfect fixes)

- From the first fix to the end of a trip, the recorded distance was within **−0.13 % to +0.41 %** of
  the true route in all five driving scenarios. The filter adds almost no error of its own.
- **The main error is the start loss: 33–133 m per trip**, depending on speed (≈ 3.6–4.1 s
  delay to the first fix). On a real phone it will be much larger: Activity Recognition
  typically reports "in vehicle" 30–90 s after driving starts, and a GPS warm start adds more.
  That could mean 0.3–1.5 km lost per trip.
- End loss was ≤ 0.2 m, because the grace period keeps recording.

## 4. Follow-up diagnostics (separate from the six; `sim/diagnostics.py`)

| Diagnostic | Result |
|---|---|
| **D1** jump held 5 s (longer than the 3 s interval) | **PASS.** 2 jump points delivered, **both rejected** by the speed rule. Distance 1.933 km (the gap to 2.0 km is again the start loss). Without the filter, the raw distance would have been 7.852 km (+5.9 km). |
| **D2** start bridge, without changing the app | Previous trip ended at the parking spot, then parked 30 s. At "enter" the system's last-known fused fix was 50 s old, 5 m accuracy, 0 m from the true start. A straight bridge to the first recorded fix = 55 m (14.3 m/s, passes the accuracy and speed rules). **Recorded 1.445 km becomes 1.500 km (−3.7 % becomes 0.0 %)**. The app's own saved "last trip end" gave the same result. |

D2 is a best case: the car had not moved before "enter" and fixes are perfect. On a real road
after a 30–90 s detection delay, a straight bridge will undercount bends and could be wrong if
the car was moved by someone else or the phone left the car.

## 5. Battery and location requests: theory only (not measured)

| Option | Location requests | Expected battery impact | Notes |
|---|---|---|---|
| Today: Activity Recognition transitions only, GPS only during trips | none between trips | Activity Recognition is designed by Google as low power (sensor hub, batched) | Recommended baseline |
| GPS during a trip at 3 s, high accuracy | GNSS on during the drive | Usually around 1–3 %/h on modern phones with the screen off (GNSS plus wake-ups) | Target ≤ 5 %/h; must be measured on phones |
| Faster first fix (1 s for the first 30 s, then 3 s) | same GNSS session, more callbacks | negligible: GNSS is already on; only extra CPU wake-ups for 30 s | Expected to cut the start loss from ~4 s to ~1–2 s |
| Continuous pre-trip buffer with high accuracy | GNSS on 24 h | **unacceptable**: roughly 20 %+ per day | Reject |
| Pre-trip buffer with balanced power (Wi-Fi/cell) | network location | low, but accuracy is about 40–100 m, too coarse to fix a 55 m loss | Reject for distance |
| Passive listener (`PRIORITY_PASSIVE`) | none: receives other apps' fixes | ≈ 0 | Unreliable: only works if another app asked for location; background delivery is throttled |
| **Start bridge from the last trip end or the last-known fix** | none (stored point / `getLastLocation`) | **0** | Recommended, as a *separately labelled estimate* |

## 6. Recommended fixes (proposals; none applied)

Changes to the spike app's tracking logic need your approval. They would be made only in
`experiments/trip-logger`, and every rule can be re-tuned offline because raw points are always stored.

| # | Fix | Why | Validation |
|---|---|---|---|
| F1 | **Stationary detection**: before counting distance, require real displacement. For example, ignore any 60 s window whose net displacement is < 50 m (wander goes back and forth; driving moves away), and use a step threshold of `max(10 m, accuracy of both fixes)`. | parked_drift: 563 m of false distance | Offline replay: a plain 20 m minimum step already removes all drift (0 m) at a cost of ≤ 1 % on the driving scenarios. The window rule is expected to cost less. Real-phone traces must confirm, because the emulator reports a constant 5 m accuracy. |
| F2 | **No-movement timeout based on displacement**: "moved < 100 m in 5 min" instead of the Fused Location speed | a false trip while parked would never end | Emulator scenario plus real phone |
| F3 | **Start bridge** from the previous trip end or a fresh last-known fix. Store it as a separate `startBridgeM` field and never silently mix it into the GPS distance. Rules: accuracy ≤ 30 m, implied speed ≤ 70 m/s, bridge ≤ 2 km, and report it as estimated. | start loss of 33–133 m on the emulator, likely 0.3–1.5 km on phones | D2 shows the mechanism; the real phone decides how useful it is |
| F4 | **Faster first fix**: 1 s interval for the first 30 s of a trip | reduces the start loss itself | Emulator (timing) plus real phone (battery) |
| F5 | **Fix the gps_spike scenario** to hold the jump ≥ 5 s, as D1 does. Keep run 1's FAIL on record; no threshold changes. | test design flaw | Re-run |
| F6 | AutoSphere: show "Server is running but the database is unavailable" for a 503 from `/health/ready`, instead of "Request failed (503)" | unclear error message | Unit test plus smoke test (can be part of Stage 2) |

**Before Stage 2:** F6 is a small mobile fix. F1–F5 only affect the trip-detection spike.
They don't block Stage 2 (authentication), but should be done before real phones are recruited,
so the week of driving tests the improved logic. The accuracy filter (> 30 m) was not
exercised at all, because the emulator always reports 5 m accuracy.

## 7. What still requires a physical Android phone

- Real GPS accuracy against the odometer (±5 % target), including high-rise areas (Marina/Downtown).
- Real **tunnel/underpass** behaviour: no fixes versus degraded fixes, and bridging around bends.
- **Activity Recognition**: does it detect driving at all, how long it takes (the real start loss), and
  false "in vehicle" events (taxi, bus, passenger, parked with the engine on).
- **Parked drift** with real reported accuracy and speed (Doppler) values, which determines F1/F2 tuning.
- **Battery** use per hour of driving and per idle day.
- Background start of the foreground service from a *real* Activity Recognition event (Android
  12+/14 rules), and OEM battery killers (Samsung, Xiaomi/Oppo).
- Usefulness of the start bridge after a real 30–90 s detection delay.
