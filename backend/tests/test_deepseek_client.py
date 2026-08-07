import json

import httpx

from app.deepseek_client import DeepSeekClient, DeepSeekSettings, ModelResponseError


def test_deepseek_client_sends_only_structured_facts_and_parses_json() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": json.dumps({"summary": "已根据受控摘要生成说明。", "recommendations": ["保留人工复核"]})}}]},
        )

    client = DeepSeekClient(
        DeepSeekSettings(enabled=True, api_key="test-key", base_url="https://example.invalid", model="demo-model", timeout_seconds=3),
        transport=httpx.MockTransport(handler),
    )

    response = client.explain("源码分析 Agent", {"rule_matches": ["config.development_mode"], "location": "settings.py"})

    assert response.summary == "已根据受控摘要生成说明。"
    assert response.recommendations == ("保留人工复核",)
    body = json.loads(requests[0].content)
    assert body["model"] == "demo-model"
    assert "test-key" not in requests[0].content.decode()
    assert body["response_format"] == {"type": "json_object"}


def test_deepseek_client_rejects_non_object_or_missing_summary() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": [{"message": {"content": "[]"}}]})

    client = DeepSeekClient(
        DeepSeekSettings(enabled=True, api_key="test-key", base_url="https://example.invalid", model="demo-model", timeout_seconds=3),
        transport=httpx.MockTransport(handler),
    )

    try:
        client.explain("报告 Agent", {"finding_count": 1})
    except ModelResponseError as error:
        assert str(error) == "model_response_invalid"
    else:
        raise AssertionError("模型非对象输出必须被拒绝")
