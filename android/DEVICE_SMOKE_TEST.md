# Android APK Smoke-Test Checklist

This checklist is for a human tester with a physical Android device. A successful CI build proves that an APK was produced; it does not prove installation or runtime behavior on a real phone.

## 1. Get the APK

For a pull-request build:
1. Open the [Android PR build workflow](https://github.com/eleptical-ai/JARVIS/actions/workflows/android-pr-build.yml).
2. Choose the successful run for the pull request and exact commit you want to test.
3. Download the `JARVIS-Android-debug-APK` artifact. It contains the debug APK and its SHA-256 sidecar.
4. Verify the checksum with `sha256sum -c jarvis-android-debug.apk.sha256` before installing.

For a build from the latest main branch, use the [Build JARVIS clients workflow](https://github.com/eleptical-ai/JARVIS/actions/workflows/build-clients.yml) and select the artifact from the intended commit.

Record the workflow run URL, commit SHA, Android version, and device model used for testing.

## 2. Install and launch
- [ ] Enable installation from the file source if Android asks; restore the previous setting afterwards.
- [ ] Install the debug APK; record any package/install error.
- [ ] Launch JARVIS and verify the screen loads without a crash or blank page.
- [ ] Rotate the device or background/resume the app; verify it recovers.
- [ ] Check network connectivity and expected cloud URL configuration.

## 3. Basic app and API checks
- [ ] Confirm the app can reach the configured JARVIS service.
- [ ] Check the service health endpoint separately; a healthy endpoint alone does not prove chat works.
- [ ] Send a harmless chat prompt and confirm a response or a clear actionable configuration error.
- [ ] Check tool listing and a safe calculator/time tool if exposed by the UI.
- [ ] If authentication is required, verify the app handles missing/invalid credentials without exposing secrets.
- [ ] Test offline/network failure and confirm the UI recovers after reconnecting.
- [ ] If voice is part of the intended release, test microphone permission, speech input, spoken response, and immediate stop/interruption.

## 4. Security and privacy
- [ ] Confirm no provider API key is bundled in the APK or stored in client-visible settings.
- [ ] Confirm logs/screenshots do not expose bearer tokens or private data.
- [ ] Verify tool calls remain allow-listed and sensitive actions require approval.
- [ ] Do not upload real private files during smoke testing; use harmless test content.

## 5. Record the outcome
Device model:  
Android version:  
Workflow run URL:  
Commit SHA:  
Test date:  
Result: PASS / FAIL / BLOCKED  
Failure details and reproduction steps:  

Do not mark the Android client release-ready until the installation and runtime checks above have evidence from the actual target device. CI produces a debug APK, not a Play Store release.
