"""OpenAI-compatible model access owned by this project.

The gateway is deliberately small: it handles credentials, provider quirks,
timeouts, a circuit breaker, streaming text, and usage normalization. Game
rules and authoritative state never live in this module.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, Iterator, Mapping, Tuple

from openai import OpenAI


class ModelConfigurationRequired(RuntimeError):
    """Raised when a player has not configured a usable model connection."""


class ModelTemporarilyUnavailable(RuntimeError):
    """Raised after repeated provider failures open the circuit breaker."""


@dataclass(frozen=True)
class EffectiveModelConfig:
    model_id: str
    base_url: str
    api_key: str
    max_tokens: int
    thinking_enabled: bool


class LLMGateway:
    """Cost-bounded adapter for an OpenAI-compatible chat completion API."""

    def __init__(
        self,
        *,
        model_id: str,
        base_url: str,
        api_key: str | None,
        temperature: float = 0.6,
        timeout_seconds: float = 20.0,
        failure_threshold: int = 3,
        cooldown_seconds: float = 30.0,
        client_factory: Callable[..., Any] = OpenAI,
    ) -> None:
        self.model = model_id.strip()
        self.base_url = base_url.strip()
        self.api_key = (api_key or "").strip()
        self.temperature = max(0.0, min(1.5, float(temperature)))
        self.timeout_seconds = max(1.0, float(timeout_seconds))
        self.failure_threshold = max(1, int(failure_threshold))
        self.cooldown_seconds = max(1.0, float(cooldown_seconds))
        self._client_factory = client_factory
        self._failure_count = 0
        self._circuit_opened_at = 0.0
        self._lock = threading.Lock()

    def effective_config(
        self, runtime: Mapping[str, Any] | None = None
    ) -> EffectiveModelConfig:
        runtime = runtime or {}
        return EffectiveModelConfig(
            model_id=str(runtime.get("model_id") or self.model).strip(),
            base_url=str(runtime.get("base_url") or self.base_url).strip(),
            api_key=str(runtime.get("api_key") or self.api_key).strip(),
            max_tokens=max(1, int(runtime.get("max_tokens") or 256)),
            thinking_enabled=bool(runtime.get("thinking_enabled", False)),
        )

    def is_configured(self, runtime: Mapping[str, Any] | None = None) -> bool:
        config = self.effective_config(runtime)
        return bool(config.model_id and config.base_url and config.api_key)

    def stream_text(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        runtime: Mapping[str, Any] | None = None,
        max_tokens_override: int | None = None,
    ) -> Iterator[Tuple[str, Dict[str, int] | None]]:
        """Yield text chunks and provider usage from the final stream frame."""
        config = self.effective_config(runtime)
        if not self.is_configured(runtime):
            raise ModelConfigurationRequired(
                "请先在游戏设置中配置模型名称、接口地址和访问密钥"
            )
        self._ensure_circuit_closed()

        client = self._client_factory(
            api_key=config.api_key,
            base_url=config.base_url,
            timeout=self.timeout_seconds,
            max_retries=1,
        )
        request: Dict[str, Any] = {
            "model": config.model_id,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": self.temperature,
            "max_tokens": min(
                config.max_tokens,
                max_tokens_override or config.max_tokens,
            ),
            "stream": True,
            "stream_options": {"include_usage": True},
        }
        if not config.thinking_enabled:
            request["extra_body"] = {"thinking": {"type": "disabled"}}

        try:
            try:
                response = client.chat.completions.create(**request)
            except Exception:
                # Some compatible providers reject the optional thinking flag.
                if "extra_body" not in request:
                    raise
                request.pop("extra_body")
                response = client.chat.completions.create(**request)

            for frame in response:
                usage = self.normalize_usage(getattr(frame, "usage", None))
                choices = getattr(frame, "choices", None) or []
                content = ""
                if choices:
                    delta = getattr(choices[0], "delta", None)
                    content = getattr(delta, "content", None) or ""
                if content or usage:
                    yield content, usage
        except Exception:
            self._record_failure()
            raise
        else:
            self._record_success()

    def _ensure_circuit_closed(self) -> None:
        with self._lock:
            if self._failure_count < self.failure_threshold:
                return
            elapsed = time.monotonic() - self._circuit_opened_at
            if elapsed < self.cooldown_seconds:
                wait_seconds = max(1, int(self.cooldown_seconds - elapsed))
                raise ModelTemporarilyUnavailable(
                    f"模型服务连续失败，已暂停请求，请约 {wait_seconds} 秒后重试"
                )
            self._failure_count = 0
            self._circuit_opened_at = 0.0

    def _record_failure(self) -> None:
        with self._lock:
            self._failure_count += 1
            if self._failure_count >= self.failure_threshold:
                self._circuit_opened_at = time.monotonic()

    def _record_success(self) -> None:
        with self._lock:
            self._failure_count = 0
            self._circuit_opened_at = 0.0

    @staticmethod
    def normalize_usage(raw_usage: Any) -> Dict[str, int] | None:
        if not raw_usage:
            return None
        if hasattr(raw_usage, "model_dump"):
            raw_usage = raw_usage.model_dump()
        elif not isinstance(raw_usage, dict):
            raw_usage = getattr(raw_usage, "__dict__", {})
        details = raw_usage.get("prompt_tokens_details") or {}
        if hasattr(details, "model_dump"):
            details = details.model_dump()
        prompt_tokens = int(raw_usage.get("prompt_tokens") or 0)
        cache_hit = int(
            raw_usage.get("prompt_cache_hit_tokens")
            or details.get("cached_tokens")
            or 0
        )
        cache_miss = raw_usage.get("prompt_cache_miss_tokens")
        if cache_miss is None:
            cache_miss = max(0, prompt_tokens - cache_hit)
        return {
            "input_cache_hit": cache_hit,
            "input_cache_miss": int(cache_miss),
            "output_tokens": int(raw_usage.get("completion_tokens") or 0),
        }
