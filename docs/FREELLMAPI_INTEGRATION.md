# Optional FreeLLMAPI integration

JARVIS supports FreeLLMAPI as an optional OpenAI-compatible gateway inside the existing hybrid provider router. This is an adapter, not a bundled copy or deployment of FreeLLMAPI.

## What this adds

- One additional provider route named `freellmapi`.
- Uses the existing bounded OpenAI-compatible HTTP client and timeout.
- Configurable gateway URL and model; defaults to `http://127.0.0.1:3001/v1` and `auto`.
- Remote gateway URLs must use HTTPS; plaintext HTTP is allowed only for loopback hosts (`localhost`, `127.0.0.1`, or `::1`).
- URLs containing embedded credentials, query strings, or fragments are rejected before the bearer token is sent.
- Uses the FreeLLMAPI unified bearer token only on server-side requests.
- Normal hybrid fallback can continue to the next configured provider when FreeLLMAPI is unavailable.

## Environment variables

Set these only in the JARVIS server environment/secret store:

| Variable | Purpose |
|---|---|
| `FREELLMAPI_API_KEY` | Unified FreeLLMAPI API token |
| `FREELLMAPI_BASE_URL` | Base URL ending in `/v1`; default `http://127.0.0.1:3001/v1` |
| `FREELLMAPI_MODEL` | Model or routing alias; default `auto` |
| `JARVIS_FREELLMAPI_FREE_ONLY_CONFIRMED` | Must be `true` to allow this provider while `JARVIS_AI_FREE_ONLY=true` |

The router never displays the token. Do not put it in Git, frontend JavaScript, browser storage, public issue reports, or chat logs.

## Strict ₹0 mode

FreeLLMAPI can accept custom OpenAI-compatible endpoints and may route to models/providers whose pricing is not controlled by JARVIS. Therefore, merely setting `JARVIS_AI_FREE_ONLY=true` is not enough to guarantee that a FreeLLMAPI request is free.

To use it in strict free-only mode:

1. Configure FreeLLMAPI itself with only provider keys and model routes that you have verified are genuinely free for your account.
2. Disable paid models and paid fallback inside its own routing chain.
3. Verify current quota, billing settings, provider terms, and any account-specific restrictions.
4. Only then set `JARVIS_FREELLMAPI_FREE_ONLY_CONFIRMED=true` in JARVIS.

That variable is an operator confirmation gate, not a technical proof of zero cost. If it is absent, JARVIS excludes FreeLLMAPI from strict free-only routing. JARVIS never enables a paid fallback on its own.

## Gateway transport security

The adapter sends the unified bearer token only after validating the configured base URL. A remote gateway must use HTTPS. Plain HTTP is permitted only for local loopback addresses, where it does not traverse the network. Invalid schemes, remote HTTP endpoints, embedded URL credentials, query strings, and fragments fail closed and are eligible for normal provider fallback. This protects the token in transit but does not establish that a remote HTTPS gateway is trustworthy; connect only to a gateway you control.

## Network and deployment boundary

FreeLLMAPI describes itself as local-first and single-user, binds to localhost by default, and warns against exposing it directly to the public internet. Keep that default.

- If JARVIS and FreeLLMAPI run on the same computer, the default loopback URL can work.
- If JARVIS runs on Render/cloud and FreeLLMAPI runs on your personal PC, `127.0.0.1` on Render means the Render container, not your PC. The two services cannot communicate through that default.
- For a remote deployment, use only a private, authenticated network path you control, and do not expose the FreeLLMAPI admin dashboard or unified API token publicly. Review the security model before connecting it.
- Do not set `HOST_BIND=0.0.0.0` or publish port 3001 directly to the internet as a shortcut.

## Upstream limitations and licensing

FreeLLMAPI's upstream README identifies the project as MIT-licensed and says it is intended for personal experimentation/learning rather than production. Its catalog, free quotas, model availability, provider terms, and premium/free catalog timing can change. Review the upstream license, security policy, release notes, and provider terms before use. This integration does not make upstream services unlimited, production-supported, or automatically free.

## Tests

The JARVIS router tests cover:
- opt-in behavior in strict free-only mode;
- configurable URL/model and default values;
- fallback to the next configured free provider;
- gateway configuration reporting when the free-only confirmation gate is absent.

Run:

```bash
python -m unittest -v test_jarvis_multi_model_router test_cloud_gateway
```
