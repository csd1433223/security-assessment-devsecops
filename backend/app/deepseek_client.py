"""DeepSeek 的最小受控适配器。

这个模块只发送由调用方构造的结构化事实摘要，不读取文件，也不记录 API Key、完整 prompt 或原始模型回复。
"""

import json
import os
from dataclasses import dataclass
from typing import Any

import httpx


class ModelResponseError(ValueError):
    """模型网络、协议或 JSON 契约不满足时的脱敏错误。"""


@dataclass(frozen=True)
class DeepSeekSettings:
    enabled: bool
    api_key: str | None
    base_url: str
    model: str | None
    timeout_seconds: float

    @classmethod
    def from_environment(cls) -> "DeepSeekSettings":
        """只读取进程环境变量；应用层不会回显任何配置值。"""
        return cls(
            enabled=os.getenv("DEEPSEEK_ENABLED", "false").strip().lower() == "true",
            api_key=os.getenv("DEEPSEEK_API_KEY") or None,
            base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/"),
            model=os.getenv("DEEPSEEK_MODEL") or None,
            timeout_seconds=float(os.getenv("DEEPSEEK_TIMEOUT_SECONDS", "20")),
        )

    @property
    def is_configured(self) -> bool:
        return self.enabled and bool(self.api_key) and bool(self.model)


@dataclass(frozen=True)
class ModelExplanation:
    summary: str
    recommendations: tuple[str, ...]


class DeepSeekClient:
    """仅用于面向人类的解释层；其输出没有写入 verified 的权限。"""

    def __init__(self, settings: DeepSeekSettings, transport: httpx.BaseTransport | None = None) -> None:
        self._settings = settings
        self._transport = transport

    @property
    def is_available(self) -> bool:
        return self._settings.is_configured

    def explain(self, role: str, facts: dict[str, Any]) -> ModelExplanation:
        if not self.is_available:
            raise ModelResponseError("model_not_configured")
        system_prompt = (
            f"你是企业软件供应链受控评估中的{role}。"
            "只基于用户消息中的结构化事实做解释，不假设未提供的事实，不输出攻击步骤、payload、命令、凭据或源码。"
            "不得声称任何风险为 verified；最终验证由确定性规则引擎决定。"
            "仅输出 JSON 对象：{\"summary\": string, \"recommendations\": string[]}。"
        )
        payload = {
            "model": self._settings.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps(facts, ensure_ascii=False, separators=(",", ":"))},
            ],
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
        }
        try:
            with httpx.Client(timeout=self._settings.timeout_seconds, transport=self._transport) as client:
                response = client.post(
                    f"{self._settings.base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self._settings.api_key}", "Content-Type": "application/json"},
                    json=payload,
                )
                response.raise_for_status()
                body = response.json()
        except (httpx.HTTPError, ValueError, TypeError) as error:
            raise ModelResponseError("model_request_failed") from error
        try:
            content = body["choices"][0]["message"]["content"]
            decoded = json.loads(content)
            if not isinstance(decoded, dict) or not isinstance(decoded.get("summary"), str):
                raise TypeError("summary missing")
            raw_recommendations = decoded.get("recommendations", [])
            if not isinstance(raw_recommendations, list) or not all(isinstance(item, str) for item in raw_recommendations):
                raise TypeError("recommendations invalid")
            return ModelExplanation(
                summary=decoded["summary"].strip()[:800],
                recommendations=tuple(item.strip()[:240] for item in raw_recommendations if item.strip()),
            )
        except (KeyError, IndexError, TypeError, json.JSONDecodeError) as error:
            raise ModelResponseError("model_response_invalid") from error
