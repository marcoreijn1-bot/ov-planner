# Third-party dependency notices

OV Planner is offered under the MIT License (see `LICENSE`). Its direct runtime/build/test dependencies are separate works and retain their own licenses:

| Dependency | Pinned version | License | Source |
|---|---:|---|---|
| icalendar | 7.3.2 | BSD-2-Clause | https://github.com/collective/icalendar |
| recurring-ical-events | 3.8.2 | LGPL-3.0 | https://github.com/niccokunzmann/python-recurring-ical-events |
| Flask | 3.1.3 | BSD-3-Clause | https://github.com/pallets/flask |
| requests | 2.34.2 | Apache-2.0 | https://github.com/psf/requests |
| Android Gradle Plugin | 8.9.1 | Apache-2.0 | https://developer.android.com/studio/releases/gradle-plugin |
| Kotlin Gradle Plugin | 2.1.10 | Apache-2.0 | https://github.com/JetBrains/kotlin |
| JUnit | 4.13.2 | EPL-1.0 | https://github.com/junit-team/junit4 |

The GitHub Actions workflow uses upstream GitHub Actions (`actions/checkout`, `actions/setup-python`, `actions/setup-java`, `actions/upload-artifact`), `android-actions/setup-android`, and `gradle/actions/setup-gradle`; their licenses and terms remain applicable. The Android SDK/build tools are provided under Google's Android SDK license and are not relicensed by this project.

These are direct dependencies and principal build tools. Transitive packages resolved by pip/Gradle may have additional notices; review the resolved dependency graph and include any required notices before distributing a release. The debug APK is a CI artifact only, not a published release.
