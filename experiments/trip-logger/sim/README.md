# Emulator trip simulation

> **What this proves:** the trip *software* works end to end. A driving event starts the
> foreground service, GPS points are recorded, bad points are rejected, stop-and-go is joined
> into one trip, and the summary is saved.
>
> **What it does NOT prove:** real GPS accuracy, battery use, whether Android's Activity
> Recognition actually detects driving, or whether a phone maker's battery manager kills the
> app. The emulator's GPS points are perfect because we send them, its battery is fake, and
> "in vehicle" is faked with an adb broadcast. **The real-phone experiment
> (`docs/trip-detection.md`) is still required and still pending.**

## How the fakes work

| Real phone | Emulator stand-in |
|---|---|
| Google Activity Recognition says IN_VEHICLE enter/exit | `adb shell am broadcast … SIM_TRANSITION` received by `SimTransitionReceiver`. It exists in **debug builds only** and is guarded by the `DUMP` permission, so only adb can trigger it. |
| GPS while driving | `adb emu geo fix lon lat alt sats speed` once per second along synthetic straight legs near Dubai |

Simulated trips are tagged `source: "simulated_ar"` and `analysis/analyze.py` ignores them.

## One-time setup

```bash
export ANDROID_HOME=$HOME/Android/Sdk; A=$ANDROID_HOME/platform-tools/adb
cd experiments/trip-logger
./gradlew :app:assembleDebug
$A install -r app/build/outputs/apk/debug/app-debug.apk
$A shell pm grant com.autosphere.triplogger android.permission.ACCESS_FINE_LOCATION
$A shell pm grant com.autosphere.triplogger android.permission.ACCESS_COARSE_LOCATION
$A shell pm grant com.autosphere.triplogger android.permission.ACCESS_BACKGROUND_LOCATION
$A shell pm grant com.autosphere.triplogger android.permission.ACTIVITY_RECOGNITION
$A shell pm grant com.autosphere.triplogger android.permission.POST_NOTIFICATIONS
```

## Run

```bash
python3 sim/run_scenarios.py --list          # what each scenario checks
python3 sim/run_scenarios.py                 # all (~25 min: it runs in real time)
python3 sim/run_scenarios.py gps_spike       # one scenario
```

Each run writes `sim/results/<UTC time>.md`, which is git-ignored.

| Scenario | Checks |
|---|---|
| city_short | 1.5 km with a red light; trip ends by `vehicle_exit` after the 2-min grace period |
| highway | 8 km at 120 km/h, within ±3 % |
| gps_spike | a 3 km jump is rejected by the speed rule; distance stays 2.0 km |
| tunnel | 1.2 km with no GPS is bridged (3.2 km total, ±5 %) |
| stop_and_go | exit, then re-enter within 2 min, gives **one** trip |
| parked_drift | false "in vehicle" while parked with ±15 m drift should record under 50 m |

The script brings the app to the foreground before each scenario. A real activity-recognition
event lets Android start a location foreground service from the background, but an adb broadcast
does not. So a background-start failure on the emulator would not tell us anything about a real
phone, and we avoid that case.
