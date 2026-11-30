# JARVIS provider response size limits

Updated: 30 November 2026

JARVIS bounds provider HTTP response bodies before decoding or parsing JSON. This
limits memory consumed by malformed responses and by endpoints configured by the
operator. It does not replace timeouts, request-rate controls, or provider quotas.

| Adapter | Maximum bytes read before parsing |
|---|---:|
| Hybrid chat/completions router | 1 MiB + 1-byte overflow sentinel |
| Direct cloud gateway (OpenAI-compatible and Anthropic Messages) | 1 MiB + 1-byte overflow sentinel |
| OpenAI Responses API adapter | 2,000,000 bytes + 1-byte overflow sentinel |

The extra byte is read only to distinguish a body that is exactly at the limit
from one that exceeds it. Oversized direct-gateway responses return the
sanitized error code `AI_PROVIDER_RESPONSE_TOO_LARGE`; no response body or
credential is included in the error.

Regression tests mock HTTP responses and do not contact any provider. This
protects the bounded-read behavior but does not validate real provider
availability, quotas, billing, or live fallback behavior.
