# JARVIS Entertainment & Community Hub

## Available in the browser UI

- Personal catalogue for movies, series, anime, shorts, live/radio, podcasts and documentaries.
- User-entered HTTP(S) links, title, category and tags.
- Search and category filters, favourites and recent history.
- Direct audio/video playback where the browser supports the URL and codec.
- Local audio/video file playback from a temporary browser object URL.
- Watch-position resume for compatible catalogue URLs.
- VTT and SRT subtitle file loading.
- Kids-mode filter for items explicitly tagged 18+, adult, mature or nsfw.
- Local community rooms with posts, likes, comments and native share/copy support.

## Privacy and storage

The catalogue, favourites, watch history, progress and local community board are stored in the browser's local storage on the current device/profile. They are not uploaded, account-synced or visible to other JARVIS users. Browser storage can be cleared by the user or evicted by the browser. Local media files are not uploaded; their temporary object URLs are revoked when playback is stopped or the page closes.

## Media rights and technical limits

Only add media URLs that the user owns or is authorised to access. JARVIS does not scrape commercial catalogues, bypass DRM, subscriptions, geo-restrictions, paywalls or provider protections. A provider page may open in a new tab; direct playback depends on public URL access, CORS, codec and browser support. HLS/DASH are not guaranteed. The browser cannot guarantee persistent offline downloads of remote streams; use the provider's official offline feature where offered.

## Not implemented yet

- Authenticated multi-device library and watch-progress sync.
- Multi-user community feed, rooms, DMs, moderation, abuse reporting and server-side persistence.
- Licensed metadata and playback integrations with commercial providers.
- Provider-authorised download manager with quotas, storage controls and integrity checks.
- Real-device and cross-browser media playback test matrix.


The Android client is a WebView wrapper for the same hosted JARVIS web interface. The separate Nearby Connections mesh chat remains part of the stacked Android work in PR #50; the entertainment hub does not create a separate native media backend.
