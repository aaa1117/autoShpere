# 0004 — Manual-only mileage without Google Play Services

- **Status:** Accepted by product owner (2026-12-02)

## Context
Activity Recognition and Fused Location come from Google Play Services, which
recent Huawei phones (common in the Gulf) do not have.

## Decision
`drive-detect` reports `googlePlayServices`; `resolveTrackingMode()` returns
`manual-only` when it is false (or Android < 10, or the native module is missing).
Those users get every feature except automatic trips. Huawei HMS support may be
evaluated after the MVP.

## Consequences
- Automatic tracking UI must always be optional and hidden/disabled in manual-only mode.
- The app must be fully useful without automatic tracking.
