# Technical Feedback & Feature Request: Google Colab MCP & Official Antigravity Integration

This document summarizes hands-on findings from running multi-hour PyTorch GPU training and evaluation workloads via Google Colab's hosted MCP server (`https://colaboratory.googleapis.com/mcp`) inside Google Antigravity, along with concrete product and API suggestions.

---

## 1. Feature Request: First-Party Colab MCP Integration in Antigravity

**Current friction**:
- Today, connecting Antigravity to `https://colaboratory.googleapis.com/mcp` requires manually creating a Google Cloud project, configuring an OAuth consent screen, generating a custom `clientId` / `clientSecret`, and hand-editing `mcp_config.json`.

**Proposal**:
- Ship **Google Colab** as an **official first-party plugin in the Antigravity Marketplace** (alongside Google Drive / Docs / Sheets) with **one-click Google OAuth sign-in**, zero manual GCP credential setup, and built-in runtime status visibility in the Antigravity UI.

---

## 2. Reliability & Workflow Improvements for `colaboratory.googleapis.com/mcp`

Based on multi-hour Tesla T4 sessions (training, evaluation, and artifact download):

### (a) Long-Running `execute_code` HTTP/2 Transport Stability
- **Observed**: Synchronous `execute_code` calls lasting 2–4+ minutes frequently hit transient transport errors (`HTTP/2 client connection lost`, `unexpected EOF`, `Bad Gateway`, or `TLS handshake timeout`). Even when retrying with the exact same `session` + `executionId`, repeated EOFs can occur before the response is retrieved.
- **Suggestion**: Add server-side keepalive pings / chunked heartbeat frames on long `execute_code` streams and make `executionId` reattachment more resilient to proxy resets.

### (b) Native Async Job / Streaming Log Tool
- **Observed**: `execute_code` has a 600s cutoff. Any GPU training job longer than 10 minutes must be manually wrapped in `nohup ... &` and polled via repeated `execute_code` calls.
- **Suggestion**: Provide first-class async primitives such as `start_background_command`, `tail_logs(job_id)`, and `get_job_status(job_id)` so agents can monitor long training runs cleanly without shell workarounds.

### (c) Idle-Reclaim Awareness of Active Background GPU Processes
- **Observed**: If an agent's download stalls or polling pauses while a `nohup` GPU training process is actively utilizing the GPU, the runtime can still be reclaimed as idle, losing unsaved checkpoints on `/content`.
- **Suggestion**: Factor active GPU utilization (`nvidia-smi` compute processes) into the runtime idle timer, or expose a lightweight `keepalive` / `heartbeat` RPC.

### (d) Built-in Resumable File Transfer / Longer Proxy Token Lifetime
- **Observed**: Transferring 60–400 MB checkpoints requires calling `get_runtime` for a ~1-hour proxy token and writing custom `Range`-based chunked HTTP download/upload scripts. If the proxy stalls near token expiry, transfers fail with `404` and must be restarted with a refreshed token.
- **Suggestion**: Add native resumable `upload_file` / `download_file` MCP tools (or a dedicated resumable transfer endpoint with automatic token refresh).

---

## 中文摘要（给 Google 团队的技术建议）

1. **官方集成进 Antigravity 插件市场**：建议将 Google Colab MCP 作为 Antigravity 官方一等插件内置，支持 Google 账号一键 OAuth 登录，省去用户手动在 Google Cloud Console 申请 `clientId`/`clientSecret` 并手改 `mcp_config.json` 的门槛。
2. **提升长耗时 `execute_code` 的 HTTP/2 稳定性**：实测 2–4 分钟以上的同步调用容易触发 `HTTP/2 client connection lost` / `EOF` / `Bad Gateway`，建议增加流式保活帧并强化 `executionId` 断线重连。
3. **提供原生异步任务与日志流工具**：突破 `execute_code` 600 秒上限，提供后台任务启动、状态查询与日志 tail 接口，避免每次手写 `nohup`。
4. **空闲回收感知 GPU 后台进程**：建议将活跃 GPU 计算进程纳入空闲判定，避免长跑训练或大文件传输抖动时误回收运行时。
5. **内置断点续传文件传输能力**：减少用户手写代理 Token + `Range` 分块下载脚本的负担，并支持长传输过程中的 Token 自动续期。
