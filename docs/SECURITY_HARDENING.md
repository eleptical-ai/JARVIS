# Security hardening notes (branch `hardening/dos-and-public-chat`)

## Fixed
1. **Unauthenticated DoS via public chat.** `calculate ((((((9**100)**100)**100)**100)**100)**100)**100` passed the old
   per-exponent check (each exponent <= 100) but nests into an astronomically large computation, freezing a worker and the CPU
   of a free-tier instance. The calculator now bounds every intermediate value (<= 4096 bits) and rejects such input in microseconds.
2. **Public chat quota was shared by everyone on Render.** The limiter keyed on the socket peer, which is Render's proxy for all
   visitors. `JARVIS_TRUSTED_PROXY_HOPS=1` (set in `render.yaml`) now uses the address the trusted proxy appended to
   `X-Forwarded-For`; client-supplied left-hand entries are ignored. Default `0` keeps the old behaviour for local runs.
3. **Anonymous input was written to the shared memory file.** `handle_message(..., remember=False)` is now used for public chat.
4. Memory read-modify-write is locked and uses a per-thread temp file; the in-memory job table is capped at 500.
5. A non-ASCII `Authorization` header raised `TypeError` and dropped the connection; it now returns 401.
6. Safe Mode no longer blocks plain questions ("What is a message queue?"); imperative actions and common Hindi verbs still need approval.
7. Responses carry `X-Content-Type-Options`, `Referrer-Policy` and `X-Request-ID`; logs strip query strings and redact secrets.

## Not changed / needs the owner
* The live smoke workflow failed on 5 of the last 9 scheduled runs; the logs are not readable with the available token, so the
  cause (cold start, provider quota, or the `AI_MODEL` value `gemini-3.8-flash` in `render.yaml`) is unconfirmed. Verify that model name
  against your provider's current list.
* `/api/public-chat` is an open, unauthenticated proxy to your AI provider (8 requests/hour/client). Consider turning it off
  (`JARVIS_PUBLIC_CHAT=false`) or capping provider spend.
* Legacy `apps/android/` and `apps/windows/` duplicate client implementations and their old build workflow have been removed; `android/` and `desktop/` are the maintained client paths.
* The built EXE/APK were not downloaded or tested (artifact storage is unreachable from the review sandbox).
