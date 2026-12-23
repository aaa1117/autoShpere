# Trip Logger: real-phone driving-detection experiment

A small standalone **native Android app** (Kotlin, no React Native) that measures how well
automatic trip detection works on real phones in the UAE. Plan and pass criteria:
[`docs/trip-detection.md`](../../docs/trip-detection.md).

**Isolation:** separate Gradle project and separate app id (`com.autosphere.triplogger`),
installed *next to* AutoSphere. No AutoSphere code depends on it, and nothing is sent to
any server.

## What it measures

| Question | How |
|---|---|
| GPS accuracy | Raw GPS points saved per trip; distance compared with **odometer readings** the tester types in |
| Battery use | Battery % at start/end of each trip; trips where the phone was charging are excluded |
| Detection reliability | Every Activity Recognition event is logged, with its delivery delay, time to first GPS fix, and the "start gap" (distance between where the last trip ended and where this one was first seen). A large gap means the start of a drive, or a whole drive, was missed. Trips cut off because Android killed the app are counted. |
| False detections | After every trip, the tester labels it: *my car · other car · taxi · bus/metro · no trip* |
| Bluetooth as a hint | Connected Bluetooth audio devices are recorded per trip |
| OS restrictions | Failed or blocked foreground-service starts (Android 12+/14+) and system restarts are logged |

## How it works

1. Android's Activity Recognition says "in vehicle", and the app starts a foreground service
   (notification: *TEST: recording trip*).
2. It records GPS every 2–3 s, saving each point immediately (so data survives if the app is killed).
3. "In vehicle" ends, then a 2-minute grace period (for traffic lights), then the trip is saved.
   Safety stops: no movement for 10 min, or 4 h total.
4. A notification asks "who was driving?" The tester can also label trips in the app.

## Build & install

```bash
export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64 ANDROID_HOME=$HOME/Android/Sdk
cd experiments/trip-logger
./gradlew :app:testDebugUnitTest :app:assembleDebug     # unit tests + APK
$ANDROID_HOME/platform-tools/adb install -r app/build/outputs/apk/debug/app-debug.apk
```

The APK (`app/build/outputs/apk/debug/app-debug.apk`) can also be sent to other testers
(they must allow "install unknown apps").

## Tester instructions (one week)

1. Open **AutoSphere Trip Logger (TEST)** and complete *1. Setup*. Every line should show ✓:
   - Grant permissions. Then **Allow location "all the time"**: Android opens Settings, choose *Allow all the time*.
   - Disable battery optimisation. On **Xiaomi/Redmi/Oppo/Huawei** also enable *Autostart*
     and set battery to *No restrictions* in the phone's own settings.
2. Tap **Start monitoring**. Then use the phone normally; you don't need to open the app.
3. **Every driving day:** photograph the odometer and enter it under *3. Odometer* before
   the first drive and after the last drive.
4. **Label every trip** from the notification or in the app. Please include at least one taxi
   or Careem/Uber ride, one ride as a passenger, and one metro or bus ride if possible.
5. Write down anything odd (e.g. "drove 08:10 to the office, no notification appeared").
6. At the end: **5. Export** and send the zip.

Privacy: the export contains precise GPS traces of the tester's movements. Share it only
with the project team and delete it after analysis.

## Analysis

```bash
python3 analysis/analyze.py phone-a.zip phone-b.zip phone-c.zip
# Try different filter settings on the same data without re-driving:
python3 analysis/analyze.py --max-accuracy 20 --min-step 10 phone-a.zip
python3 -m unittest discover -s analysis/tests      # tests for the analysis itself
```

The report prints, per phone: false-detection rate, distance error vs odometer, battery % per
hour of driving, detection delays, start gaps (missed drives), app kills / blocked starts, and
Bluetooth presence.
