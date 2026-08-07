# 企业软件供应链安全评估工作台（受控 V1）

这是一个独立运行的 Vue 3 + FastAPI + MySQL 项目，用一个**登记的课程源码夹具**演示企业软件供应链安全评估的完整闭环：授权确认、源码指纹、四阶段编排、确定性规则、受控验证、事件回放与 HTML 报告。

它不是公网扫描器或攻击自动化工具：不接受公网目标、远程仓库或任意路径；不执行任意 Shell；不生成攻击 payload；不读取凭据；不向外部模型发送源码；隔离检查容器没有网络、Docker Socket 或宿主机写权限。

## 架构与结论边界

```text
Vue 3 工作台
    │ HTTP / WebSocket（仅重放已落库事件）
FastAPI API + 受控运行时
    │
MySQL：项目、阶段、Agent 摘要、事件、发现、报告
    │
登记课程夹具 + 固定确定性规则
```

四个阶段严格按下列顺序执行：

```text
environment_scan → code_analysis → vulnerability_verify → report_generate
```

一次成功运行会产生协调、环境检查、源码分析、受控验证、报告、运行与审计六份独立 `AgentRun` 摘要。这里的 “Agent” 是职责明确、可测试的受控函数编排，**不是六个独立 LLM**。

- 静态匹配只能产生 `suspected`；
- 只有登记夹具的固定规则与明确证据能产生 `verified`；
- 模型文本绝不能把发现升级为 `verified`；开启 `DEEPSEEK_ENABLED=true` 后，六个角色会调用 DeepSeek 生成受控解释，但确定性规则引擎仍独占 `verified` 写权限。

## 运行前准备

需要：Docker Desktop、Python/uv、Node.js、pnpm。

项目二使用自己的 MySQL 容器和端口，不依赖项目一。复制配置模板后，仅在未提交的 `.env` 填写本机值；不要把 `.env`、数据库导出、token 或密码提交到 Git。

```bash
cd /Users/mac/开发/待归档项目/项目实战/安全评估_企业软件DevSecOps
cp .env.example .env
docker compose up -d mysql
docker compose ps
```

等待 MySQL 显示 `healthy` 后，再迁移数据库：

```bash
set -a
source .env
set +a
cd backend
uv sync --group dev
uv run alembic upgrade head
uv run alembic current
```

预期最终 revision 为 `0006_runtime_state (head)`。`uv` 如果提示当前激活虚拟环境路径不同，可使用 `uv run --active alembic current`；这不影响数据库内容。

## 启动后端和前端

在两个独立终端中运行。后端只绑定本机回环地址：

```bash
cd /Users/mac/开发/待归档项目/项目实战/安全评估_企业软件DevSecOps
set -a
source .env
set +a
cd backend
uv run uvicorn app.main:app --host 127.0.0.1 --port 8002
```

健康检查：

```bash
curl http://127.0.0.1:8002/api/v1/health
```

第二个终端：

```bash
cd /Users/mac/开发/待归档项目/项目实战/安全评估_企业软件DevSecOps/frontend
pnpm install
VITE_API_BASE_URL=http://127.0.0.1:8002 pnpm dev --host 127.0.0.1 --port 5175
```

打开终端输出的本机地址。若 `5175` 已被占用，Vite 可能切换到 `5176`；后端已允许这两个本机来源。`VITE_API_BASE_URL` 必须是后端服务根地址，前端会自行添加 `/api/v1/security`。

## 演示主流程

1. 填写演示用户，勾选“仅分析已授权课程夹具”。
2. 创建 `demo_source` 项目；系统计算文件清单、大小和内容指纹。
3. 点击“启动四阶段评估”。成功后看板会显示固定顺序阶段、六个 Agent 事件、`suspected` 与 `verified` 两类发现。
4. 点击“阅读受控报告”。报告含来源指纹、隔离边界、阶段时间线、资源限制、发现、未完成项和人工复核提示。
5. 要演示删除：新建一个项目但不要启动，点击停止，再在停止状态下二次确认删除。已完成项目不能删除。

## DeepSeek 六角色模式

将未提交 `.env` 中的 `DEEPSEEK_ENABLED` 设为 `true`，并配置 `DEEPSEEK_API_KEY`、`DEEPSEEK_BASE_URL`、`DEEPSEEK_MODEL` 后，协调、环境检查、源码分析、受控验证、报告、运行与审计六个角色都会调用同一个 DeepSeek 模型，但使用不同职责 Prompt 与严格 JSON 输出。

- 应用只向模型发送文件清单、规则 ID、证据是否存在、发现数量和阶段状态等受控摘要；不发送完整源码、`.env`、凭据、任意用户路径或 Docker 输出。
- 模型输出只能丰富面向人的说明与修复建议；所有模型发现最多是 `suspected` 或 `needs_review`。
- 只有本地确定性验证闸门可以写入 `verified`。
- 模型超时、网络失败或输出非法 JSON 时，任务不会失败或卡住，而是记录 `deterministic_fallback` 并继续走本地规则路径。
- 看板的 `agent.status` 事件会显示角色、`model_mode` 与 `model_status`，便于演示调用、降级和审计轨迹。

## 验证命令

后端：

```bash
cd backend
uv run pytest -q
uv run ruff check app tests
```

前端：

```bash
cd frontend
pnpm test:unit
pnpm build
```

课程夹具隔离边界（只读取项目内夹具，无网络）：

```bash
cd /Users/mac/开发/待归档项目/项目实战/安全评估_企业软件DevSecOps
docker compose -f isolation-compose.yaml config
docker compose -f isolation-compose.yaml run --rm fixture-inspector
```

## 常见问题

- 浏览器显示 `Failed to fetch`：确认后端仍在 `127.0.0.1:8002`，并确认前端启动时指定了同一个 `VITE_API_BASE_URL`；更改后端 CORS 或 `.env` 后需要重启后端。
- `uv run alembic` 找不到命令：先在 `backend` 执行 `uv sync --group dev`；若正在使用上层 `.venv`，追加 `--active`。
- MySQL 连接失败：先运行 `docker compose ps`，等待 `healthy`，再确认 `.env` 中的应用数据库 URL 指向本项目 Compose 映射端口。不要把该 URL 粘贴到公开聊天、Issue 或 Git 提交中。
- 停止 Docker：`docker compose stop mysql`；需要删除**本项目**数据库数据时才运行 `docker compose down -v`。后者会删除项目二 MySQL volume，运行前请确认不需要保留本地数据。

## 证据与限制

可复查证据位于 [evidence/安全评估_企业软件DevSecOps](../evidence/安全评估_企业软件DevSecOps)。项目当前 V1 已完成课程夹具演示闭环；它不声称对真实生产系统得出安全结论。未来若引入 DeepSeek，只能输入脱敏、结构化证据摘要，用于解释或修复建议草稿，并且必须保持 `suspected` / `needs_review`，不能改变确定性验证结论。
