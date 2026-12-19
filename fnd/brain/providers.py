"""Provider profiles.

Each provider is declared once as a ``ProviderProfile``. Auth, base URL, API
mode, model defaults and fallback models are read from this table, so the rest
of the brain does not keep a second copy.

Local providers come first and need no key. Hosted providers read their own
environment variable (for example ``OPENROUTER_API_KEY``). One env var can
hold a comma-separated list of keys for the credential pool.
"""

from __future__ import annotations

from dataclasses import dataclass

API_CHAT = "chat_completions"
API_ANTHROPIC = "anthropic_messages"


@dataclass(frozen=True)
class ProviderProfile:
    """Everything the brain needs to call one inference provider."""

    id: str
    name: str
    api_mode: str
    base_url: str = ""
    env_vars: tuple[str, ...] = ()
    base_url_env: tuple[str, ...] = ()
    default_model: str = ""
    models: tuple[str, ...] = ()
    local: bool = False
    requires_key: bool = True
    note: str = ""

    def public(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "api_mode": self.api_mode,
            "base_url": self.base_url,
            "env_vars": list(self.env_vars),
            "base_url_env": list(self.base_url_env),
            "default_model": self.default_model,
            "models": list(self.models),
            "local": self.local,
            "requires_key": self.requires_key,
            "note": self.note,
        }


PROVIDERS: tuple[ProviderProfile, ...] = (
    # Local, open-weight models. No API key needed.
    ProviderProfile(
        id="ollama",
        name="Ollama (local)",
        api_mode=API_CHAT,
        base_url="http://127.0.0.1:11434/v1",
        base_url_env=("OLLAMA_HOST",),
        default_model="qwen3",
        models=("qwen3", "qwen2.5", "llama3.2", "mistral", "phi4", "gemma3"),
        local=True,
        requires_key=False,
        note="Run `ollama pull qwen3` first. Free and offline.",
    ),
    ProviderProfile(
        id="vllm",
        name="vLLM (local)",
        api_mode=API_CHAT,
        base_url="http://127.0.0.1:8000/v1",
        env_vars=("VLLM_API_KEY",),
        base_url_env=("VLLM_BASE_URL",),
        default_model="",
        models=(),
        local=True,
        requires_key=False,
        note="Start vLLM with --enable-auto-tool-choice --tool-call-parser hermes.",
    ),
    ProviderProfile(
        id="llamacpp",
        name="llama.cpp server (local)",
        api_mode=API_CHAT,
        base_url="http://127.0.0.1:8080/v1",
        base_url_env=("LLAMA_CPP_BASE_URL", "LLAMACPP_BASE_URL"),
        default_model="",
        models=(),
        local=True,
        requires_key=False,
        note="Start llama-server with --jinja so tool calls run.",
    ),
    ProviderProfile(
        id="lmstudio",
        name="LM Studio (local)",
        api_mode=API_CHAT,
        base_url="http://127.0.0.1:1234/v1",
        env_vars=("LM_API_KEY",),
        base_url_env=("LMSTUDIO_BASE_URL",),
        default_model="",
        models=(),
        local=True,
        requires_key=False,
        note="Enable the local server in LM Studio and use a tool-capable model.",
    ),
    ProviderProfile(
        id="custom",
        name="Custom OpenAI-compatible endpoint",
        api_mode=API_CHAT,
        base_url="",
        env_vars=("CUSTOM_API_KEY",),
        base_url_env=("CUSTOM_BASE_URL",),
        default_model="",
        models=(),
        local=False,
        requires_key=False,
        note="Set CUSTOM_BASE_URL (and CUSTOM_API_KEY if the server needs one).",
    ),
    # Hosted providers, bring your own key.
    ProviderProfile(
        id="openrouter",
        name="OpenRouter",
        api_mode=API_CHAT,
        base_url="https://openrouter.ai/api/v1",
        env_vars=("OPENROUTER_API_KEY",),
        base_url_env=("OPENROUTER_BASE_URL",),
        default_model="meta-llama/llama-3.3-70b-instruct:free",
        models=(
            "meta-llama/llama-3.3-70b-instruct:free",
            "qwen/qwen3-235b-a22b:free",
            "deepseek/deepseek-chat",
            "anthropic/claude-sonnet-4.5",
        ),
        note="Has free open-weight models. Paid models need credits.",
    ),
    ProviderProfile(
        id="nous",
        name="Nous Portal",
        api_mode=API_CHAT,
        base_url="https://inference-api.nousresearch.com/v1",
        env_vars=("NOUS_API_KEY",),
        base_url_env=("NOUS_BASE_URL",),
        default_model="",
        models=(),
        note="Nous Research inference portal.",
    ),
    ProviderProfile(
        id="openai",
        name="OpenAI",
        api_mode=API_CHAT,
        base_url="https://api.openai.com/v1",
        env_vars=("OPENAI_API_KEY",),
        base_url_env=("OPENAI_BASE_URL",),
        default_model="gpt-4o-mini",
        models=("gpt-4o-mini", "gpt-4o", "gpt-4.1-mini"),
    ),
    ProviderProfile(
        id="anthropic",
        name="Anthropic",
        api_mode=API_ANTHROPIC,
        base_url="https://api.anthropic.com",
        env_vars=("ANTHROPIC_API_KEY", "ANTHROPIC_TOKEN", "CLAUDE_CODE_OAUTH_TOKEN"),
        base_url_env=("ANTHROPIC_BASE_URL",),
        default_model="claude-sonnet-4-5",
        models=("claude-sonnet-4-5", "claude-haiku-4-5", "claude-opus-4-1"),
        note="Native Messages API.",
    ),
    ProviderProfile(
        id="gemini",
        name="Google Gemini",
        api_mode=API_CHAT,
        base_url="https://generativelanguage.googleapis.com/v1beta/openai",
        env_vars=("GEMINI_API_KEY", "GOOGLE_API_KEY"),
        base_url_env=("GEMINI_BASE_URL",),
        default_model="gemini-2.5-flash",
        models=("gemini-2.5-flash", "gemini-2.5-pro"),
        note="Uses the OpenAI-compatible endpoint.",
    ),
    ProviderProfile(
        id="deepseek",
        name="DeepSeek",
        api_mode=API_CHAT,
        base_url="https://api.deepseek.com/v1",
        env_vars=("DEEPSEEK_API_KEY",),
        base_url_env=("DEEPSEEK_BASE_URL",),
        default_model="deepseek-chat",
        models=("deepseek-chat", "deepseek-reasoner"),
    ),
    ProviderProfile(
        id="groq",
        name="Groq",
        api_mode=API_CHAT,
        base_url="https://api.groq.com/openai/v1",
        env_vars=("GROQ_API_KEY",),
        base_url_env=("GROQ_BASE_URL",),
        default_model="llama-3.3-70b-versatile",
        models=("llama-3.3-70b-versatile", "llama-3.1-8b-instant"),
        note="Fast hosting for open-weight models.",
    ),
    ProviderProfile(
        id="together",
        name="Together AI",
        api_mode=API_CHAT,
        base_url="https://api.together.xyz/v1",
        env_vars=("TOGETHER_API_KEY",),
        base_url_env=("TOGETHER_BASE_URL",),
        default_model="meta-llama/Llama-3.3-70B-Instruct-Turbo",
        models=("meta-llama/Llama-3.3-70B-Instruct-Turbo",),
        note="Cloud hosting for open-weight models.",
    ),
    ProviderProfile(
        id="fireworks",
        name="Fireworks AI",
        api_mode=API_CHAT,
        base_url="https://api.fireworks.ai/inference/v1",
        env_vars=("FIREWORKS_API_KEY",),
        base_url_env=("FIREWORKS_BASE_URL",),
        default_model="accounts/fireworks/models/llama-v3p3-70b-instruct",
        models=("accounts/fireworks/models/llama-v3p3-70b-instruct",),
    ),
    ProviderProfile(
        id="huggingface",
        name="Hugging Face Inference Providers",
        api_mode=API_CHAT,
        base_url="https://router.huggingface.co/v1",
        env_vars=("HF_TOKEN", "HUGGINGFACE_API_KEY"),
        base_url_env=("HF_BASE_URL",),
        default_model="",
        models=(),
        note="Open-weight models through the HF router.",
    ),
    ProviderProfile(
        id="mistral",
        name="Mistral",
        api_mode=API_CHAT,
        base_url="https://api.mistral.ai/v1",
        env_vars=("MISTRAL_API_KEY",),
        base_url_env=("MISTRAL_BASE_URL",),
        default_model="mistral-large-latest",
        models=("mistral-large-latest", "mistral-small-latest"),
    ),
    ProviderProfile(
        id="xai",
        name="xAI (Grok)",
        api_mode=API_CHAT,
        base_url="https://api.x.ai/v1",
        env_vars=("XAI_API_KEY",),
        base_url_env=("XAI_BASE_URL",),
        default_model="grok-4",
        models=("grok-4", "grok-code-fast-1"),
    ),
)

_BY_ID: dict[str, ProviderProfile] = {profile.id: profile for profile in PROVIDERS}

ALIASES: dict[str, str] = {
    "claude": "anthropic",
    "google": "gemini",
    "llama.cpp": "llamacpp",
    "llama_cpp": "llamacpp",
    "lm-studio": "lmstudio",
    "lm_studio": "lmstudio",
    "hf": "huggingface",
    "hugging-face": "huggingface",
    "together-ai": "together",
    "together_ai": "together",
    "groq-cloud": "groq",
    "nous-research": "nous",
    "nousresearch": "nous",
    "local": "ollama",
}

# Local targets are probed first, then hosted providers that have a key.
LOCAL_ORDER: tuple[str, ...] = ("ollama", "vllm", "llamacpp", "lmstudio")
HOSTED_ORDER: tuple[str, ...] = (
    "openrouter",
    "openai",
    "anthropic",
    "gemini",
    "deepseek",
    "groq",
    "together",
    "fireworks",
    "huggingface",
    "mistral",
    "xai",
    "nous",
)


def normalise_provider_id(value: str) -> str:
    cleaned = (value or "").strip().lower()
    return ALIASES.get(cleaned, cleaned)


def get_provider(provider_id: str) -> ProviderProfile | None:
    return _BY_ID.get(normalise_provider_id(provider_id))


def list_providers() -> list[ProviderProfile]:
    """Local providers first, then hosted providers."""
    return sorted(PROVIDERS, key=lambda profile: (not profile.local, profile.name.lower()))
