# 0002 — Confirmed vs estimated mileage

- **Status:** Accepted (2026-12-02)

## Context
A phone cannot read the car's odometer over ordinary Bluetooth. GPS distance is an
estimate with known gaps (late detection, tunnels, taxis).

## Decision
- `odometer_readings` holds **confirmed** values only (user-entered, from a service record, or initial).
- `trips` holds **user-confirmed** trip summaries (distance estimated by GPS).
- Displayed estimate = last confirmed reading + confirmed trips since it; always shown with "≈" and a distinct style.
- Uncertain trips are never added automatically; pending trips live on the phone until the user decides.
- Raw GPS points stay on the phone; only summaries are uploaded.

## Consequences
- Users always know which number is real. Reminders may *warn* using estimates but never mark work as done.
- We can measure estimate accuracy each time a confirmed reading arrives.
