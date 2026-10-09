# JARVIS

Personal AI assistant project by Vivek Shende.

## Current repository contents

- `jarvis_agent_core_v3.py`: standard-library HTTP agent core with health, chat, calculator, system-time, memory and approval-gate behavior.
- `jarvis_cloud.py`: cloud gateway, bearer-token protection for chat/approval routes, optional OpenAI-compatible provider adapter, and routes for Excel task-pane assets.
- `excel-addin/`: Excel Task Pane starter UI and a manifest template.
- `test_agent_core_v3.py` and `test_cloud_gateway.py`: Python unit tests.
- `render.yaml`: free-tier deployment blueprint template.
- `.github/workflows/python-tests.yml`: syntax and unit-test workflow.

## Status: starter implementation, not live

The files have been committed to this private GitHub repository. The latest observed GitHub Actions run for commit `fa1562b3bc24869409d2ebb4e47cf5b0b184aaa0` completed successfully on 2026-10-09, including the configured CI checks. A live public service has **not** been deployed, and Excel end-to-end testing has not been confirmed. The hosting account still needs to authorize deployment and generate the server token.

## Important limitations

- The default deployment config is an example; it does not make a paid AI API free. Normal cloud chat needs a provider endpoint and a valid key/quota. Without it, calculator/time functions may work while general chat reports degraded mode.
- The Excel manifest includes placeholder URLs. Replace them with the real HTTPS service URL after hosting, then validate/sideload the manifest in Excel 2021.
- The task-pane bearer token is entered in the client UI; this is only suitable for a trusted personal test setup. A public multi-user product should use per-user authentication.
- The approval route only records approval; it does not execute OS actions.
- File-based memory is not isolated per user and is not suitable for a public multi-user production service.

## Free-first plan

1. Keep hosting on a free tier only; do not add payment details or activate a paid plan.
2. Deploy the API and check `/api/health`.
3. Configure an AI provider only if a genuinely free quota is available and confirmed.
4. Replace manifest placeholders and install the Excel add-in.
5. Run CI and manual Excel checks before calling the integration complete.
