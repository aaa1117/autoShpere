# drive-detect (local Expo module, Kotlin)

Native Android code for automatic driving detection. It is autolinked by Expo
(local modules in `mobile/modules/` are picked up automatically at build time).

| Stage | Capability |
|-------|-----------|
| 1 ✅ | `getCapabilities()` → Android version, manufacturer, Google Play Services present; `resolveTrackingMode()` |
| Spike | Activity Recognition transitions + foreground location service on real phones |
| 9 | Pending trips stored on device, permission helpers, events to JS |

Native code changes require rebuilding the app (`npm run android`), not just a reload.
