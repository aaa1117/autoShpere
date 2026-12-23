# Automatic Trip Detection: Design & Real-Device Spike

Status: **spike app built: `experiments/trip-logger/`** (tester guide in its README). Runs before Stage 2. The production design (Stage 9) will be
written from what the spike measures.

## Why a spike first

Automatic mileage is the riskiest feature. Android version rules, phone-maker battery
killers, and GPS quality in the UAE can make it unreliable no matter how good the code
is. We will measure it on real phones **before** designing screens or a backend for it.
The spike is a **separate native test app** (`experiments/trip-logger/`, own app id), not part of
AutoSphere. Code that proves itself is rewritten into `mobile/modules/drive-detect` in Stage 9.

## What the spike builds

1. **Driving detection.** We register for Activity Recognition *transitions*
   (`IN_VEHICLE` ENTER and EXIT) through a `PendingIntent` broadcast receiver. Android
   wakes the app only when they happen.
2. **Trip recording.** On `IN_VEHICLE` ENTER, a **foreground service** starts with
   `foregroundServiceType="location"` and a visible notification ("Recording trip…").
   It requests Fused Location updates at high accuracy, every 2–5 s.
   On EXIT, plus a 2-minute grace period for traffic lights and fuel stops, the
   service stops.
3. **Distance calculation.** Points with accuracy worse than 30 m are dropped, as are
   jumps that imply more than 250 km/h. The distance is the sum of the remaining
   segments.
4. **Local log.** Each trip is saved to a file on the phone: start/end time, distance,
   number of points, first-fix delay, and whether a Bluetooth device was connected.
   The debug screen lists the trips and can export them.

Permissions involved: `ACTIVITY_RECOGNITION`, `ACCESS_FINE_LOCATION`,
`ACCESS_BACKGROUND_LOCATION` (granted separately, and on Android 11+ through Settings),
`FOREGROUND_SERVICE`, `FOREGROUND_SERVICE_LOCATION`, `POST_NOTIFICATIONS`, and
`BLUETOOTH_CONNECT` (optional hint only).

## Test protocol (about 1 week)

- **Devices:** at least 3 phones with Google Play Services. One should be a Samsung,
  one a Xiaomi/Redmi or Oppo (aggressive battery management), and one a Pixel or another
  near-stock Android phone. Android 12 or newer, with at least one on Android 14+.
- **Drives:** normal daily driving, plus deliberate cases: a short trip under 2 km,
  highway (E11/E311), a tunnel or underpass, dense high-rise areas (Marina/Downtown),
  a taxi or ride-hailing trip, a trip as a passenger in someone else's car, and the
  phone left in a pocket with the screen off.
- **Ground truth:** photo of the car's odometer before and after each driving day.

## Pass criteria (decide go / adjust / drop)

| Measure | Target |
|---------|--------|
| Drives detected (≥ 2 km) | ≥ 90 % |
| Distance error per day vs odometer | within ±5 % |
| Detection delay (start of driving → recording) | median ≤ 60 s |
| Extra battery per hour of driving | ≤ 5 % |
| Trips missed because the OS killed the app | 0 on Pixel/Samsung, documented on others |
| Taxi/passenger trips | detected and shown for the user to reject (never auto-counted) |

**Outcome options:**
- **Go:** build Stage 9 as planned.
- **Adjust:** for example, rely more on the Bluetooth hint, or add a "start trip" button.
- **Drop:** make automatic tracking a post-MVP feature. Manual mileage already covers
  the MVP.

## What you will need

- An Android phone with Google Play Services connected over USB (or the same Wi-Fi) for
  the first install. Other testers install a debug APK.
- About 1 week of normal driving, and odometer photos.
