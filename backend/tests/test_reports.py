from importlib import import_module


def test_html_report_preserves_evidence_boundary_and_escapes_dynamic_fields() -> None:
    reports = import_module("app.reports")

    html = reports.render_html_report(
        fingerprint="abc123",
        findings=(
            reports.ReportFinding(
                status="verified",
                severity="medium",
                location="settings.py<script>",
                evidence="课程夹具规则确认开发模式配置。",
                recommendation="关闭开发模式。",
            ),
        ),
    )

    assert "源码指纹：abc123" in html
    assert "只读夹具、无网络、无 Docker Socket、无任意 Shell、未执行攻击验证。" in html
    assert "settings.py&lt;script&gt;" in html
    assert "课程夹具规则确认开发模式配置。" in html
    assert "阶段执行时间线" in html
    assert "资源与范围限制" in html
    assert "未完成项" in html
    assert "payload" not in html.lower()
