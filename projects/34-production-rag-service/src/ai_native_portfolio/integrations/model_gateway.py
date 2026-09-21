from __future__ import annotations

from dataclasses import dataclass, asdict
import os
from typing import Iterable

from .transport import HttpTransport, UrllibTransport, TransportError


@dataclass(frozen=True)
class ChatMessage:
    role: str
    content: str


@dataclass(frozen=True)
class ModelRequest:
    messages: tuple[ChatMessage, ...]
    max_tokens: int = 512
    temperature: float = 0.0
    response_format: dict | None = None
    trace_id: str | None = None


@dataclass(frozen=True)
class ModelResponse:
    provider: str
    model: str
    content: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    finish_reason: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


class ModelProviderError(RuntimeError):
    pass


class OpenAICompatibleProvider:
    """Adapter for OpenAI-compatible /v1/chat/completions endpoints.

    This covers local vLLM and other compatible gateways without binding the
    portfolio to a single commercial model provider.
    """

    def __init__(
        self,
        *,
        base_url: str,
        model: str,
        api_key_env: str = "MODEL_API_KEY",
        provider_name: str = "openai-compatible",
        transport: HttpTransport | None = None,
        timeout_s: float = 30.0,
        require_api_key: bool = True,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key_env = api_key_env
        self.provider_name = provider_name
        self.transport = transport or UrllibTransport()
        self.timeout_s = timeout_s
        self.require_api_key = require_api_key

    def _headers(self) -> dict[str, str]:
        key = os.getenv(self.api_key_env, "").strip()
        if self.require_api_key and not key:
            raise ModelProviderError(f"missing API key environment variable: {self.api_key_env}")
        headers = {"Content-Type": "application/json"}
        if key:
            headers["Authorization"] = f"Bearer {key}"
        return headers

    def generate(self, request: ModelRequest) -> ModelResponse:
        payload: dict = {
            "model": self.model,
            "messages": [asdict(m) for m in request.messages],
            "max_tokens": request.max_tokens,
            "temperature": request.temperature,
        }
        if request.response_format is not None:
            payload["response_format"] = request.response_format
        if request.trace_id:
            payload["user"] = request.trace_id
        try:
            response = self.transport.request(
                "POST",
                f"{self.base_url}/v1/chat/completions",
                headers=self._headers(),
                json_body=payload,
                timeout_s=self.timeout_s,
            )
        except TransportError as exc:
            raise ModelProviderError(str(exc)) from exc
        if response.status < 200 or response.status >= 300:
            raise ModelProviderError(f"unexpected HTTP status {response.status}")
        data = response.data or {}
        try:
            choice = data["choices"][0]
            content = choice["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ModelProviderError("invalid chat-completions response payload") from exc
        usage = data.get("usage") or {}
        return ModelResponse(
            provider=self.provider_name,
            model=data.get("model", self.model),
            content=content,
            prompt_tokens=int(usage.get("prompt_tokens", 0) or 0),
            completion_tokens=int(usage.get("completion_tokens", 0) or 0),
            finish_reason=choice.get("finish_reason"),
        )


class VLLMProvider(OpenAICompatibleProvider):
    def __init__(self, *, base_url: str = "http://vllm:8000", model: str = "local-model", transport: HttpTransport | None = None, timeout_s: float = 30.0) -> None:
        super().__init__(
            base_url=base_url,
            model=model,
            api_key_env="VLLM_API_KEY",
            provider_name="vllm",
            transport=transport,
            timeout_s=timeout_s,
            require_api_key=False,
        )


class ModelGateway:
    """Ordered provider failover with explicit error evidence."""

    def __init__(self, providers: Iterable[OpenAICompatibleProvider]) -> None:
        self.providers = tuple(providers)
        if not self.providers:
            raise ValueError("at least one provider is required")

    def generate(self, request: ModelRequest) -> ModelResponse:
        errors: list[str] = []
        for provider in self.providers:
            try:
                return provider.generate(request)
            except ModelProviderError as exc:
                errors.append(f"{provider.provider_name}:{exc}")
        raise ModelProviderError("all providers failed: " + " | ".join(errors))
