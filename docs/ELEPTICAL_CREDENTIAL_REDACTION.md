# Eleptical credential redaction formats

The public-documentation collector runs `clean_text()` before storing collected text in the local corpus. In addition to common API-key assignments, provider token shapes, authorization headers, and PEM/OpenSSH private-key blocks, the current defense-in-depth patterns cover:

- HTTP and HTTPS URL user-info credentials (for example, `https://user:password@example.invalid/path`).
- Compact JWT-shaped values with three base64url segments.

These checks are heuristic. They are not a data-loss-prevention system and cannot guarantee detection of every credential, encoding, custom token, or secret split across documents. They can also redact a string that resembles a credential even when it is a synthetic example.

## Safe handling requirements

- Keep source documents untrusted and do not execute collected content.
- Review privacy, license, attribution, factual quality, and prompt-injection risks before reuse or training.
- Keep Gitleaks enabled on both Git history and the working tree.
- Add regression tests using synthetic values assembled at runtime; never add real credentials to fixtures.
- If a new secret format is discovered, add a narrow detector and a positive test plus an ordinary-documentation false-positive guard.

The collector does not call an AI provider, download model weights, or train a model.
