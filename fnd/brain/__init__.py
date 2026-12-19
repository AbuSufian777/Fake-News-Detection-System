"""Hermes-style model brain for the detector.

The brain does not ship a model. It connects the project to any model the user
already has: a local open-weight model (Ollama, vLLM, llama.cpp, LM Studio) or
a hosted provider through an API key. It gives the project:

``providers``   a registry of provider profiles (base URL, env vars, API mode)
``runtime``     credential, endpoint and fallback-chain resolution
``client``      chat/tool calls with retries, key rotation and fallback
``tools``       fact-check tools the model can call
``prompts``     system prompt assembly in stable/context/volatile tiers
``loop``        the tool-calling agent loop with a turn budget
``sessions``    SQLite transcript storage
``cli``         ``python -m fnd.brain`` status, providers and chat commands
"""

from __future__ import annotations

from .client import BrainClient, LLMResponse, ModelTarget, ProviderError, ToolCall
from .loop import BrainAgent, BrainResult
from .providers import ProviderProfile, get_provider, list_providers
from .runtime import ResolvedRuntime, resolve_runtime
from .tools import Tool, ToolRegistry, build_default_tools

__all__ = [
    "BrainAgent",
    "BrainClient",
    "BrainResult",
    "LLMResponse",
    "ModelTarget",
    "ProviderError",
    "ProviderProfile",
    "ResolvedRuntime",
    "Tool",
    "ToolCall",
    "ToolRegistry",
    "build_default_tools",
    "get_provider",
    "list_providers",
    "resolve_runtime",
]
