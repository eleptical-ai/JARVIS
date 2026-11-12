"""Capability catalogue for free and freemium AI services.

Catalogue entries are discovery metadata, not a claim of permanent free access.
Only adapters marked runtime_supported are wired into the JARVIS model router.
Other entries remain disabled until their current terms, quotas, privacy, and
technical adapter are reviewed. No credentials or network calls are made here.
"""
from __future__ import annotations

PROVIDERS = (
    # LLM and inference providers
    {"name": "Google AI Studio", "category": "llm", "runtime": "gemini", "status": "runtime_supported", "free_policy": "quota_and_terms_change"},
    {"name": "GroqCloud", "category": "llm", "runtime": "groq", "status": "runtime_supported", "free_policy": "quota_and_terms_change"},
    {"name": "OpenRouter", "category": "llm", "runtime": "openrouter", "status": "runtime_supported", "free_policy": "free_model_route_only"},
    {"name": "Mistral La Plateforme", "category": "llm", "runtime": "mistral", "status": "runtime_supported", "free_policy": "experiment_tier_verify"},
    {"name": "Cloudflare Workers AI", "category": "llm", "runtime": "cloudflare", "status": "runtime_supported", "free_policy": "daily_allowance_verify"},
    {"name": "Cohere", "category": "llm", "runtime": "cohere", "status": "runtime_supported", "free_policy": "evaluation_only_verify"},
    {"name": "Ollama", "category": "local_llm", "runtime": "ollama", "status": "runtime_supported", "free_policy": "local_hardware_cost"},
    {"name": "LM Studio", "category": "local_llm", "runtime": None, "status": "catalog_only", "free_policy": "local_hardware_cost"},
    {"name": "Hugging Face", "category": "llm_hosting", "runtime": None, "status": "catalog_only", "free_policy": "quota_and_model_license_verify"},
    {"name": "Cerebras", "category": "llm", "runtime": None, "status": "catalog_only", "free_policy": "quota_and_terms_verify"},
    {"name": "Together AI", "category": "llm", "runtime": None, "status": "catalog_only", "free_policy": "credits_or_quota_verify"},
    {"name": "Fireworks AI", "category": "llm", "runtime": None, "status": "catalog_only", "free_policy": "credits_or_quota_verify"},
    {"name": "DeepInfra", "category": "llm", "runtime": None, "status": "catalog_only", "free_policy": "credits_or_quota_verify"},
    {"name": "SambaNova", "category": "llm", "runtime": None, "status": "catalog_only", "free_policy": "quota_and_terms_verify"},
    {"name": "NVIDIA NIM", "category": "llm", "runtime": None, "status": "catalog_only", "free_policy": "credits_or_account_terms_verify"},
    {"name": "Novita AI", "category": "llm", "runtime": None, "status": "catalog_only", "free_policy": "credits_or_quota_verify"},
    {"name": "Hyperbolic", "category": "llm", "runtime": None, "status": "catalog_only", "free_policy": "credits_or_quota_verify"},
    {"name": "Z.ai", "category": "llm", "runtime": None, "status": "catalog_only", "free_policy": "quota_and_terms_verify"},
    {"name": "Puter", "category": "llm_aggregator", "runtime": None, "status": "catalog_only", "free_policy": "usage_and_terms_verify"},
    {"name": "AIML API", "category": "llm_aggregator", "runtime": None, "status": "catalog_only", "free_policy": "credits_or_quota_verify"},
    # Image and video
    {"name": "Stability AI", "category": "image", "runtime": None, "status": "catalog_only", "free_policy": "credits_or_paid_usage_verify"},
    {"name": "Replicate", "category": "image_video_audio", "runtime": None, "status": "catalog_only", "free_policy": "pay_per_run_unless_free_credit"},
    {"name": "Leonardo AI", "category": "image", "runtime": None, "status": "catalog_only", "free_policy": "daily_credit_and_terms_verify"},
    {"name": "Pollinations", "category": "image", "runtime": None, "status": "catalog_only", "free_policy": "service_limits_and_terms_verify"},
    {"name": "Clipdrop", "category": "image", "runtime": None, "status": "catalog_only", "free_policy": "quota_and_terms_verify"},
    {"name": "Kling AI", "category": "video", "runtime": None, "status": "catalog_only", "free_policy": "daily_credits_and_terms_verify"},
    # Speech and audio
    {"name": "Deepgram", "category": "speech_to_text", "runtime": None, "status": "catalog_only", "free_policy": "trial_or_quota_verify"},
    {"name": "AssemblyAI", "category": "speech_to_text", "runtime": None, "status": "catalog_only", "free_policy": "trial_or_quota_verify"},
    {"name": "Whisper local", "category": "speech_to_text", "runtime": None, "status": "catalog_only", "free_policy": "local_compute_and_license_verify"},
    {"name": "Vosk", "category": "speech_to_text", "runtime": None, "status": "catalog_only", "free_policy": "local_compute_and_license_verify"},
    {"name": "SpeechBrain", "category": "speech_to_text", "runtime": None, "status": "catalog_only", "free_policy": "local_compute_and_license_verify"},
    {"name": "ElevenLabs", "category": "text_to_speech", "runtime": None, "status": "catalog_only", "free_policy": "monthly_quota_and_terms_verify"},
    {"name": "Piper", "category": "text_to_speech", "runtime": None, "status": "catalog_only", "free_policy": "local_compute_and_model_license_verify"},
    {"name": "Coqui", "category": "text_to_speech", "runtime": None, "status": "catalog_only", "free_policy": "project_status_and_model_license_verify"},
    {"name": "Bark", "category": "text_to_speech", "runtime": None, "status": "catalog_only", "free_policy": "local_compute_and_model_license_verify"},
    {"name": "Cartesia", "category": "text_to_speech", "runtime": None, "status": "catalog_only", "free_policy": "quota_and_terms_verify"},
    {"name": "Google Cloud Speech and TTS", "category": "speech", "runtime": None, "status": "catalog_only", "free_policy": "free_allowance_and_billing_guard_verify"},
    {"name": "Amazon Polly", "category": "text_to_speech", "runtime": None, "status": "catalog_only", "free_policy": "trial_allowance_and_billing_guard_verify"},
    {"name": "Suno", "category": "music", "runtime": None, "status": "catalog_only", "free_policy": "plan_terms_and_rights_verify"},
    {"name": "Udio", "category": "music", "runtime": None, "status": "catalog_only", "free_policy": "plan_terms_and_rights_verify"},
    # Embeddings, vision and OCR
    {"name": "Voyage AI", "category": "embeddings", "runtime": None, "status": "catalog_only", "free_policy": "trial_or_quota_verify"},
    {"name": "Jina AI", "category": "embeddings", "runtime": None, "status": "catalog_only", "free_policy": "quota_and_terms_verify"},
    {"name": "Nomic", "category": "embeddings", "runtime": None, "status": "catalog_only", "free_policy": "local_or_hosted_terms_verify"},
    {"name": "Mixedbread", "category": "embeddings", "runtime": None, "status": "catalog_only", "free_policy": "quota_and_terms_verify"},
    {"name": "Clarifai", "category": "vision", "runtime": None, "status": "catalog_only", "free_policy": "quota_and_terms_verify"},
    {"name": "Roboflow", "category": "vision", "runtime": None, "status": "catalog_only", "free_policy": "workspace_quota_and_license_verify"},
    {"name": "Surya OCR", "category": "ocr", "runtime": None, "status": "catalog_only", "free_policy": "local_compute_and_license_verify"},
    {"name": "OCR.space", "category": "ocr", "runtime": None, "status": "catalog_only", "free_policy": "api_quota_and_privacy_verify"},
    # Search, RAG, translation and safety
    {"name": "Tavily", "category": "search", "runtime": None, "status": "catalog_only", "free_policy": "monthly_quota_verify"},
    {"name": "Exa", "category": "search", "runtime": None, "status": "catalog_only", "free_policy": "credits_and_quota_verify"},
    {"name": "Brave Search", "category": "search", "runtime": None, "status": "catalog_only", "free_policy": "quota_and_billing_terms_verify"},
    {"name": "SerpApi", "category": "search", "runtime": None, "status": "catalog_only", "free_policy": "trial_or_quota_verify"},
    {"name": "SearXNG", "category": "search", "runtime": None, "status": "catalog_only", "free_policy": "self_hosted_infrastructure_cost"},
    {"name": "Qdrant Cloud", "category": "vector_database", "runtime": None, "status": "catalog_only", "free_policy": "free_cluster_limits_verify"},
    {"name": "Supabase", "category": "database", "runtime": None, "status": "catalog_only", "free_policy": "free_plan_limits_verify"},
    {"name": "LibreTranslate", "category": "translation", "runtime": None, "status": "catalog_only", "free_policy": "self_hosted_or_instance_terms_verify"},
    {"name": "DeepL", "category": "translation", "runtime": None, "status": "catalog_only", "free_policy": "api_free_plan_limits_verify"},
    {"name": "MyMemory", "category": "translation", "runtime": None, "status": "catalog_only", "free_policy": "daily_limits_and_terms_verify"},
    {"name": "OpenAI Moderation", "category": "safety", "runtime": None, "status": "catalog_only", "free_policy": "endpoint_and_account_terms_verify"},
    {"name": "Perspective API", "category": "safety", "runtime": None, "status": "catalog_only", "free_policy": "availability_and_terms_verify"},
)


def list_providers(category: str | None = None, status: str | None = None) -> list[dict]:
    """Return defensive copies; never include API keys or account-specific secrets."""
    rows = PROVIDERS
    if category:
        rows = tuple(item for item in rows if item["category"] == category)
    if status:
        rows = tuple(item for item in rows if item["status"] == status)
    return [dict(item) for item in rows]


def get_provider(name: str) -> dict | None:
    """Find a provider by case-insensitive display name."""
    needle = str(name).strip().casefold()
    for item in PROVIDERS:
        if item["name"].casefold() == needle:
            return dict(item)
    return None
