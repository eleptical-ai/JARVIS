# JARVIS Unified AI Ecosystem Hub

Status: **roadmap and integration registry added; provider/tool integrations are not all implemented yet.** A catalogue entry is not proof that a provider is connected or that its service is free.

This document consolidates the requested legacy and new JARVIS features into one completion-based plan. Keep the existing security model: allow-listed tools, approval gates for consequential actions, server-side secrets, bounded input/output, and no unrestricted shell/Python execution.

## Product goal

JARVIS should accept a task, infer sensible defaults, plan the work, select a suitable local or cloud model/tool, execute only permitted actions, verify the result, retry safe failures, and return the artifact or a clear blocker. It must not promise that every task is always possible: external credentials, platform restrictions, hardware, network access, and user approval can limit execution.

## Core platform

- [ ] **Unified AI router:** provider adapters, task-aware model selection, timeout/retry policy, fallback, health status, model capability registry, and free-first mode.
- [ ] **AI Council:** optional multi-model comparison, source/claim checks, disagreement reporting, and a final synthesis. Respect quotas and never treat model voting as proof of truth.
- [ ] **Local + cloud inference:** Ollama/llama.cpp/LM Studio/Jan-compatible local routes plus configured cloud providers. Detect available RAM/CPU/GPU and avoid downloading or loading models without enough disk/memory.
- [ ] **Autonomous task engine:** plan → execute approved tools → test/verify → safe retry → report. Persist task state and make cancellation/stop available.
- [ ] **Memory & knowledge:** user-controlled preferences, searchable conversation/task memory, local files, Google Drive OAuth sync, retrieval-augmented generation (RAG), deletion/export controls, and per-user isolation before multi-user deployment.
- [ ] **Security & recovery:** authentication and authorization, secret vault/environment configuration, sandboxed builds, prompt-injection defenses, allow-listed tools, least-privilege OAuth scopes, rate/cost limits, audit logs, backup/restore, signed/verified updates, dependency scanning, and emergency stop.
- [ ] **Plugin/MCP framework:** manifest, declared permissions, version compatibility, sandbox policy, install/disable/uninstall lifecycle, health checks, and audit trail.
- [ ] **News & fact checking:** current-news connectors, timestamps, original-source links, multi-source comparison, claim/evidence separation, and uncertainty labels. Do not label a story false from model opinion alone.

## Capability catalogue

### AI productivity
Email drafting/management, education and study workflows, ChatGPT-style assistants, extensions, file/spreadsheet tools, memory search, search engines, presentations, productivity workflows, translation, writing, summarization, and SEO.

### Assistants and agents
Personal assistant, chat assistant/chatbots, legal-information assistant (not a substitute for a lawyer), life assistant, AI agents, automations, task scheduler, research agent, and user-approved reverse-engagement drafting. Publishing or messaging requires official APIs, platform policy compliance, rate limits, and explicit confirmation.

### Education and language tutoring
SSC CGL first, then reusable exam packs for other exams and domains such as medical, engineering, and accounting. Generate mock tests, important questions, worked solutions, notes/PDFs, study plans, progress reports, and current-affairs practice. Language tutor supports English, Chinese, Japanese, Korean, Russian, and extensible language packs with grammar, vocabulary/SRS, conversation practice, pronunciation feedback when speech capability is available, quizzes, and cultural context.

### Coding and app builder
Code reading/writing, debugging, code explanation, broad language support through suitable models/toolchains, GitHub projects, website/UI design, no-code/low-code workflows, build/test packaging, and a “build an app” task flow that starts with sensible defaults and asks only when a decision is essential. Builds run in an isolated workspace; never execute arbitrary generated code on the host without controls.

### Browser, documents, and office
Built-in browser support, safe web research, PDF/JPG/images and document processing, OCR where configured, office documents, spreadsheets, presentations, and MS Office add-ins. Scanned PDFs require OCR; Office integration depends on host app and manifest configuration.

### Media centre
Built-in VLC-like player using a proven cross-platform playback engine such as libVLC or an equivalent compatible library. Cover common audio/video/container/subtitle formats according to installed codecs and platform licensing. Include playlists, seek, playback speed, subtitles, volume, keyboard/voice controls, and accessible file selection. “All formats” cannot be guaranteed across all devices without codec support.

### Creative studio
AI photo/image generation and editing, video editing, text-to-video, image/photo-to-video, transcription, text-to-speech, audio editing, music generation, animation, avatars, logos, image generators, and 3D asset/model generation. Integrate external services only through supported APIs; label paid/quota-bound features clearly.

### 3D design and architecture
Prompt-assisted 3D models and concept visualizations for houses, buildings, interiors, and objects. Export formats and engineering accuracy depend on the chosen CAD/3D engine. Do not present generated visuals as certified construction/structural plans.

### Data, research, and science
Data analysis/analytics, spreadsheet analysis, charts, research-paper discovery, dataset tools, scientific workflows, AI-generated-content detection as a probabilistic signal, and reproducible reports with sources. Detection scores must not be presented as definitive proof.

### Business and industry
Business, sales, e-commerce, finance education, marketing, social networks, HR, SEO, customer support, sales/conversion analytics, real estate, architecture, robotics/devices, healthcare information, and assistive technology. High-impact legal, medical, finance, and HR actions need suitable safeguards and human review.

### Entertainment and simulation
Games, AI characters, fashion/creative tools, travel planning, simulations, and relationship/lifestyle chat experiences subject to applicable safety and privacy controls. Face swap/deepfake tools require consent, provenance/watermarking where appropriate, and safeguards against impersonation or non-consensual intimate imagery.

### Device and OS support
Windows, Linux, Android, macOS, and iOS clients; Home IoT integrations; local media/device controls; and synchronized task continuity. Use explicit device pairing, per-device permissions, network segmentation guidance, and confirmations for locks, cameras, appliances, and other consequential actions. iOS/macOS features depend on platform APIs and entitlements.

## AI ecosystem sources requested

These are discovery/integration candidates, not guaranteed working connections:

- Cloud/model services: OpenAI/ChatGPT, Google Gemini/Vertex AI, Anthropic Claude, Meta Llama, Microsoft Copilot (where an official integration exists), Cohere Command, Mistral, DeepSeek, Perplexity, Hugging Face model catalogue/leaderboards.
- Local model runtimes: Ollama, LM Studio, llama.cpp, Jan, browser/WebAssembly model experiments.
- Model/API/media platforms: Replicate, Stability AI, ModelsLab, Vertex AI and other supported inference APIs.
- Frontend and developer tools: v0, Relume, Gradio, Streamlit, LangChain, Cursor, GitHub Copilot, Tabnine, Codeium/Windsurf, VS Code integrations, GitHub.
- 3D and creative tools: Luma, Kaedim, Runway, Automatic1111/Stable Diffusion and compatible providers.
- Vector/search infrastructure: Chroma, Milvus, Weaviate, Qdrant, Pinecone, Zilliz, Marqo, FAISS, Elasticsearch vector search, pgvector, Deep Lake, LanceDB.
- Data and communities: Hugging Face, Kaggle, relevant AI/ML communities and research channels.
- Optional GPU hosting: Paperspace, Vast.ai, RunPod, Lambda, Cudo Compute, QuickPod, JarvisLabs. These are optional and may incur charges.

Do not scrape private sessions, reuse personal login cookies, or treat a subscription's consumer UI access as an API credential. Use official API/OAuth methods and keep secrets server-side.

## Integration contract

Every integration must have:
1. Unique ID, category, provider, and purpose.
2. Integration kind: local runtime, API, OAuth connector, desktop capability, or discovery link.
3. Capability and platform declarations.
4. Configuration requirements and free/paid/quota notes.
5. Permission scope, data handling, timeout and resource limits.
6. Health/connection state and clear error reporting.
7. Unit/integration tests and a verified status before being marked complete.

The machine-readable catalogue lives at `config/ai_ecosystem_catalog.json`. New entries default to `planned`; they must never be displayed as connected or completed until verified.

## Completion-based delivery phases

1. **P0 — Stabilize core and security:** resolve live provider failure, verify authentication/authorization and tenant boundaries, tighten public-chat controls, scan dependencies/secrets, add cancellation and recovery tests.
2. **P1 — AI router and task engine:** normalize provider adapters, capability-aware routing, fallback, budget/resource policy, task states, verification and retry tests.
3. **P2 — Registry and plugins:** load catalogue, display available/configured/unavailable integrations honestly, plugin permissions, health checks and safe disable.
4. **P3 — Knowledge and productivity:** Google Drive OAuth with least privilege, searchable documents, browser research, office/file tools, news and citations.
5. **P4 — Education and language tutor:** SSC CGL practice workflow, PDF output, grading/explanations, study planner, language packs and speech-dependent tests.
6. **P5 — Developer/app builder:** isolated workspaces, GitHub integration, project templates, code/test/build pipeline, artifact packaging and rollback.
7. **P6 — Media and creative studio:** media playback, image/audio/video generation/editing and 3D tools behind capability/codec/provider checks.
8. **P7 — Cross-platform and IoT:** Windows/Linux first, Android and macOS validation, iOS capabilities within platform limits, paired IoT devices and per-action permissions.
9. **P8 — Business, research and industry modules:** staged rollout with domain-specific controls and human review.
10. **P9 — Release validation:** CI green, live smoke tests, security tests, provider quota checks, real-device installation, backup/restore rehearsal, release notes, and verified status report.

## Definition of done

A feature is **Verified Complete** only when code is merged, automated tests pass, required configuration is documented, and relevant live/device checks pass. A roadmap entry, mock, UI card, API key field, or successful build alone is not completion evidence.
