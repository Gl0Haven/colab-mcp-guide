# Google Colab MCP Setup Guide & Long-Run Toolkit

A sanitized configuration template, setup guide, and resumable file-transfer helper for connecting MCP clients (such as Google Antigravity) to Google Colab's hosted remote MCP endpoint (`https://colaboratory.googleapis.com/mcp`).

> **Note**: This repository does **not** redistribute any proprietary Google server binary or personal credentials. It provides a clean configuration template, workflow practices verified on multi-hour Tesla T4 runs, a generic resumable transfer script, and constructive product feedback for the Google Colab & Antigravity teams.

---

## 1. Quick Setup (Remote Colab MCP via OAuth)

1. **Create a Google Cloud OAuth Client**:
   - Open [Google Cloud Console → APIs & Services → Credentials](https://console.cloud.google.com/apis/credentials).
   - Configure the OAuth consent screen (External / Testing is fine; add your own Google account as a test user).
   - Create an **OAuth 2.0 Client ID** (Desktop app or Web application with the redirect URI required by your MCP client).
2. **Add the Colab MCP entry** to your MCP client's `mcp_config.json` using [`mcp_config.example.json`](./mcp_config.example.json):
   ```json
   {
     "mcpServers": {
       "colab": {
         "serverUrl": "https://colaboratory.googleapis.com/mcp",
         "oauth": {
           "clientId": "<YOUR_GOOGLE_OAUTH_CLIENT_ID>.apps.googleusercontent.com",
           "clientSecret": "<YOUR_GOOGLE_OAUTH_CLIENT_SECRET>"
         },
         "timeoutSeconds": 600
       }
     }
   }
   ```
3. **Authorize**: Restart or reload your MCP client and complete the Google OAuth sign-in flow when prompted.

---

## 2. Best Practices for Multi-Hour GPU Runs

1. **Run long training detached (`nohup`)**:
   - `execute_code` enforces a 600s execution cutoff. For training runs longer than 10 minutes, launch via `nohup python3 -u train.py > run.log 2>&1 &` and check progress periodically rather than blocking a single `execute_code` call.
2. **Keep periodic heartbeats**:
   - Send a lightweight `execute_code` check (e.g., `ps`, `nvidia-smi`, log tail) every ~8 minutes to prevent Colab from reclaiming an active background GPU runtime as idle.
3. **Transfer large files via the Runtime Proxy (`Range` chunks)**:
   - Call `get_runtime` to obtain `connectionInfo.url` and `connectionInfo.token` (valid ~1 hour), then use [`scripts/colab_transfer.py`](./scripts/colab_transfer.py) for resumable 2 MiB `Range` downloads with SHA-256 verification:
   ```bash
   export COLAB_PROXY_URL="https://<your-runtime-proxy>.prod.r.colab.dev"
   export COLAB_PROXY_TOKEN="<token-from-get_runtime>"

   # Upload
   python scripts/colab_transfer.py upload ./train.py content/work/train.py

   # Resumable download with SHA-256 verification
   python scripts/colab_transfer.py download content/results_core.zip ./results_core.zip --sha256 <expected_sha256>
   ```
4. **Keep downloadable archives compact**:
   - Export FP16 weights (`safetensors`) and logs/metrics rather than bundling multi-hundred-MB optimizer states (`AdamW`) into a single download zip.
5. **Release runtimes cleanly**:
   - Call `delete_runtime` once artifacts are downloaded and hash-verified.

---

## 3. Product Feedback & Feature Requests

- See [`GOOGLE_FEEDBACK.md`](./GOOGLE_FEEDBACK.md) for a structured bilingual (EN/ZH) technical feedback report covering official Antigravity integration and long-run reliability improvements.
- See [`OUTREACH_TEMPLATES.md`](./OUTREACH_TEMPLATES.md) for concise templates to share this feedback via X/Twitter DM, email, or Antigravity's in-app feedback form.

---

## 中文简要说明

本仓库提供连接 Google Colab 远程 MCP 端点（`https://colaboratory.googleapis.com/mcp`）的**脱敏配置模板**、**长时 GPU 训练防断联经验**、**断点续传脚本**以及**给 Google Colab / Antigravity 团队的功能与稳定性建议**：

1. 复制 `mcp_config.example.json` 并在本地填入你自己在 Google Cloud Console 创建的 OAuth `clientId` 与 `clientSecret`（切勿提交到仓库）。
2. 长训练任务建议通过 `nohup` 挂后台运行，每 8 分钟做一次轻量心跳查询（`ps` / `nvidia-smi` / 日志尾行）。
3. 权重与结果包下载建议使用 `scripts/colab_transfer.py` 走 2 MiB `Range` 断点续传并校验 SHA-256。
4. 详细技术反馈见 [`GOOGLE_FEEDBACK.md`](./GOOGLE_FEEDBACK.md)。
