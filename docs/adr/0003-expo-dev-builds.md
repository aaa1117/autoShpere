# 0003 — Expo with development builds + local Kotlin module

- **Status:** Accepted by product owner (2026-12-02)

## Context
We need React Native + TypeScript and our own native Android (Kotlin) code for
driving detection and background tracking.

## Decision
- Expo SDK (58 at time of writing) with **development builds** (`expo-dev-client`), not Expo Go.
- Native code lives in a **local Expo module**: `mobile/modules/drive-detect/` (Kotlin, Expo Modules API). It is autolinked into the app at build time.
- `android/` is **generated** (`npx expo prebuild`) and not committed; native configuration goes through `app.json` and config plugins (Continuous Native Generation).
- Routing with Expo Router (`mobile/src/app/`).

## Consequences
- Native changes need a rebuild (`npm run android`); JS changes hot-reload.
- Manifest permissions / services for tracking will be added via the module's
  `AndroidManifest.xml` and, where needed, a small config plugin — never by hand-editing `android/`.
- CI builds a debug APK on every push to prove the Kotlin module compiles.
