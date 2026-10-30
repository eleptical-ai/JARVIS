# JARVIS Nearby Mesh Chat

## Included in this build

- Android Nearby Connections using the P2P Cluster strategy.
- Nearby advertising and discovery from the native Android client.
- Permission-gated connection acceptance.
- Text messages to currently connected JARVIS peers.
- Best-effort relay/fan-out between currently connected peers with message-ID de-duplication.
- Bounded in-memory message-ID cache to reduce relay loops.
- Explicit stop control and peer count.

## Important boundaries

This is an initial JARVIS implementation inspired by the offline-messaging use case; it does not copy the uploaded APK's code. It requires compatible JARVIS builds running on nearby Android devices with Bluetooth/Wi-Fi radios enabled. Delivery is best-effort and only to peers currently connected while the app is active.

Not implemented or verified yet: background/always-on relay, durable store-and-forward, end-to-end identity/key management, attachments, Nostr protocol/relay synchronization, geohash rooms, contact/DM/group management, read receipts, iOS interoperability, and real-device interoperability testing. Do not claim these features are available until separately implemented and tested.

Nearby Connections is not free satellite internet and does not create internet access. It provides local peer-to-peer connectivity only.
