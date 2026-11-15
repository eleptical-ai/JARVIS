# Legacy Android project (not the release source)

This directory is a retained legacy snapshot. The maintained Android application and
current Android build workflow use the repository-root `android/` project.

Do not build or publish an APK from this directory. Its application configuration
and launcher implementation are older than the root project. It is intentionally
retained for now so that no potentially useful historical source is deleted before
a maintainer completes a file-by-file comparison.

Any future cleanup should first verify that no unique source, user data, or release
workflow still depends on this directory, then remove it in a separate reviewed PR.
