# OV Planner Android (minimal native module)

Free, native Android app component. Alarm data is stored locally so accepted alarms survive network loss and reboot. The app owns only its own planner AlarmManager PendingIntents; it never queries, updates or deletes alarms created in another app.

## Build

Open this `android/` directory in Android Studio (free) with Android SDK installed; allow Gradle sync and build `app` debug APK. This repository does not include wrapper binaries or SDK. Install the APK manually on the test phone. No production service or alarm is enabled by this source alone.

## Pairing/configuration

Set `BuildConfig.PLANNER_BASE_URL` to the HTTPS origin of a configured OV Planner server and provide the existing per-device bearer token in the app setup UI (to be implemented; no token is compiled in). TLS certificate verification is required; cleartext HTTP is disabled. Server sync endpoint contract is `GET /api/mobile/plan` and `POST /api/mobile/alarm-status`; the currently available server has not yet been verified to implement these endpoints. Until it does, the app safely retains current local alarms and reports sync failure.

## Safety

- Exact alarms require Android's exact-alarm special access where applicable; user must grant it.
- Local alarm storage is private app storage; after plan receipt, alarms continue offline.
- BOOT_COMPLETED and exact-alarm permission changes re-arm only IDs stored by this app.
- 19:00 and rain alerts are notifications, not third-party Clock alarms.
- The status sender reports `CONFIRMED` only after `AlarmManager` accepts the app's PendingIntent and `PendingIntent.getBroadcast(..., FLAG_NO_CREATE)` confirms it exists; this is OS scheduling confirmation, not evidence of audible delivery. Device-level checks remain required.
- No UI onboarding, server pairing, API transport, handset build or physical acceptance is claimed complete by the skeleton until built/tested on device.
