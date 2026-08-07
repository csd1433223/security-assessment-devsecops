"""受控安全评估报告。

报告只汇总已持久化的证据和边界说明；动态字段会转义，避免发现内容被当成 HTML 执行。
"""

from dataclasses import dataclass
from html import escape


@dataclass(frozen=True)
class ReportFinding:
    status: str
    severity: str
    location: str
    evidence: str
    recommendation: str


def _list(items: tuple[str, ...]) -> str:
    return "".join(f"<li>{escape(item)}</li>" for item in items)


def render_html_report(
    fingerprint: str,
    findings: tuple[ReportFinding, ...],
    stages: tuple[tuple[str, str], ...] = (),
    resource_summary: str = "每阶段最多 5 分钟；总项目最多 15 分钟；最多 1 CPU、1 GiB 内存。",
    unfinished_items: tuple[str, ...] = ("本报告仅适用于登记课程夹具，生产环境仍需人工复核。",),
) -> str:
    finding_html = "".join(
        "<li>"
        f"<strong>{escape(item.status)} · {escape(item.severity)}</strong><br>"
        f"{escape(item.location)}<br>{escape(item.evidence)}<br>"
        f"建议：{escape(item.recommendation)}"
        "</li>"
        for item in findings
    )
    timeline_html = "".join(
        f"<li><strong>{escape(name)}</strong><span>{escape(stage_status)}</span></li>"
        for name, stage_status in stages
    ) or "<li>尚无可展示的阶段记录。</li>"
    return (
        "<!doctype html><html lang='zh-CN'><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        "<title>受控安全评估报告</title>"
        "<style>body{margin:0;background:#f4f7fb;color:#16263b;font:16px/1.7 -apple-system,BlinkMacSystemFont,'PingFang SC','Microsoft YaHei',sans-serif}main{max-width:920px;margin:0 auto;padding:42px 32px 64px}header{padding:28px 30px;border-radius:16px;background:linear-gradient(135deg,#102a43,#1d4d65);color:#fff}header p{margin:0;color:#94e3d4;font-size:12px;font-weight:700;letter-spacing:.12em}h1{margin:8px 0 0;font-size:32px;line-height:1.25}section{margin-top:20px;padding:24px 28px;background:#fff;border:1px solid #dce5ef;border-radius:14px;box-shadow:0 8px 24px #183b5610}h2{margin:0 0 12px;font-size:20px;color:#163a58}p{margin:8px 0}ul{padding-left:22px;margin:10px 0}li{margin:10px 0}.meta{color:#526579}.boundary{border-left:4px solid #3db7a0;padding-left:14px}.status{display:inline-block;margin-left:10px;padding:2px 9px;border-radius:999px;background:#e4f6f1;color:#176c5c;font-size:13px}.warning{background:#fff7e3;border-color:#f3d075}</style>"
        "<main><header><p>CONTROLLED SECURITY ASSESSMENT · EVIDENCE REPORT</p>"
        "<h1>企业软件供应链安全评估报告</h1>"
        f"<p>源码指纹：{escape(fingerprint)}</p></header>"
        "<section><h2>授权与隔离边界</h2>"
        "<p class='boundary'>只读夹具、无网络、无 Docker Socket、无任意 Shell、未执行攻击验证。</p></section>"
        "<section><h2>阶段执行时间线</h2><ul>"
        f"{timeline_html}</ul></section>"
        "<section><h2>资源与范围限制</h2>"
        f"<p>{escape(resource_summary)}</p></section>"
        "<section><h2>发现</h2><ul>"
        f"{finding_html}</ul></section>"
        "<section class='warning'><h2>未完成项</h2><ul>"
        f"{_list(unfinished_items)}</ul></section>"
        "<section><h2>人工复核</h2><p>本报告仅适用于登记课程夹具，不代表生产系统安全结论。</p></section>"
        "</main>"
        "</body></html>"
    )
