# Outreach Templates (X/Twitter DM, Email & Antigravity In-App Feedback)

Replace `<GITHUB_REPO_URL>` with your published GitHub repository URL before sending.

---

## 1. X / Twitter DM (Short & Direct — English)

> Hi! I've been using Google Colab's remote MCP (`colaboratory.googleapis.com/mcp`) inside Antigravity to run multi-hour PyTorch GPU experiments, and the workflow is genuinely awesome.
>
> One quick suggestion: it would be huge if Colab MCP were officially integrated into Antigravity's Plugin Marketplace with one-click Google OAuth (right now it requires manually creating a GCP OAuth client and editing `mcp_config.json`).
>
> I also wrote up a short setup guide + 4 concrete reliability notes from real T4 runs (HTTP/2 EOF on long calls, async job/log support, GPU-aware idle timeout, resumable file transfer): `<GITHUB_REPO_URL>`
>
> Would love to see first-party Colab support in Antigravity!

---

## 2. Email to Google / Antigravity / Colab Team (English)

**Subject**: Feature Request & Field Feedback: Official Colab MCP Integration in Antigravity

Hi team,

I've been using Google Colab's hosted MCP endpoint (`https://colaboratory.googleapis.com/mcp`) with Antigravity for multi-hour GPU ML experiments. Being able to orchestrate Colab runtimes directly from an agent is a great workflow, and I'd like to share one feature request plus a few concrete reliability findings from real T4 runs:

1. **Official Antigravity Integration**: Making Google Colab a first-party plugin in Antigravity's Marketplace with one-click Google OAuth (similar to Google Drive/Docs) would remove the friction of manually creating a GCP OAuth client and editing `mcp_config.json`.
2. **Long-Call HTTP/2 Stability**: `execute_code` calls lasting 2–4+ minutes occasionally hit `HTTP/2 client connection lost`, `EOF`, or `Bad Gateway` even with `executionId` reattachment.
3. **Native Async Jobs & Log Tailing**: Because `execute_code` cuts off at 600s, multi-hour training requires manual `nohup` wrappers and polling.
4. **GPU-Aware Idle Reclaim & Resumable Transfers**: Factoring active GPU processes into idle timeouts and adding a built-in resumable file transfer tool (beyond the 1-hour proxy token + manual `Range` requests) would make long ML runs much more reliable.

I put together a clean, sanitized setup guide and full feedback notes here:
`<GITHUB_REPO_URL>`

Thanks for building Antigravity and Colab MCP!

Best regards,
`<Your Handle / Name>`

---

## 3. Antigravity In-App Feedback Form (Short & Structured — English)

**Category**: Feature Request / Plugin & MCP Integration

**Summary**: Official first-party Google Colab MCP plugin in Antigravity Marketplace + long-run reliability improvements

**Details**:
- **Request**: Officially integrate Google Colab MCP (`https://colaboratory.googleapis.com/mcp`) into Antigravity's built-in Plugins / Marketplace with one-click Google OAuth sign-in (removing the need to manually create GCP OAuth credentials and edit `mcp_config.json`).
- **Observed pain points during multi-hour T4 GPU runs**:
  1. Transient `HTTP/2 client connection lost` / `EOF` / `Bad Gateway` errors on multi-minute `execute_code` calls.
  2. Lack of native async background job + log streaming tools (forcing manual `nohup` workarounds past the 600s cutoff).
  3. Idle runtime reclamation not accounting for active background GPU processes.
  4. Manual `Range` download scripts required for large checkpoints due to 1-hour proxy token expiry.
- **Reference notes**: `<GITHUB_REPO_URL>`

---

## 4. 中文版简短私信 / 反馈参考

> 你好！我最近在 Antigravity 里接入了 Google Colab 的远程 MCP（`colaboratory.googleapis.com/mcp`）跑了多轮数小时的 T4 GPU 实验，体验很顺手。
>
> 非常希望团队能把 **Colab MCP 官方集成到 Antigravity 插件市场**，支持 Google 账号一键 OAuth 登录（目前还需要自己去 GCP 建 OAuth 客户端并手改 `mcp_config.json`）。
>
> 我顺手整理了一份脱敏配置指南和 4 条长跑实测改进建议（长连接 HTTP/2 断流、原生后台任务/日志流、GPU 进程防误回收、大文件断点续传），放在这里供参考：`<GITHUB_REPO_URL>`。期待官方内置支持！
