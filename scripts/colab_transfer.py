"""Resumable chunked download and upload helper for Google Colab MCP runtime proxy.

Reads connection details strictly from environment variables (no hardcoded secrets):
  COLAB_PROXY_URL   - connectionInfo.url returned by colab:get_runtime
  COLAB_PROXY_TOKEN - connectionInfo.token returned by colab:get_runtime

Examples:
  # Upload a local file to /content/work/train.py
  python scripts/colab_transfer.py upload ./train.py content/work/train.py

  # Resumable 2 MiB Range download of /content/results.zip
  python scripts/colab_transfer.py download content/results.zip ./results.zip --sha256 <expected_sha256>
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import ssl
import sys
import time
import urllib.request
from pathlib import Path


def _build_ssl_context() -> ssl.SSLContext:
    try:
        import truststore
        return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    except Exception:
        try:
            import certifi
            return ssl.create_default_context(cafile=certifi.where())
        except Exception:
            return ssl.create_default_context()


def _get_env() -> tuple[str, str]:
    url = os.environ.get("COLAB_PROXY_URL", "").rstrip("/")
    token = os.environ.get("COLAB_PROXY_TOKEN", "").strip()
    if not url or not token:
        raise SystemExit("ERROR: Set COLAB_PROXY_URL and COLAB_PROXY_TOKEN environment variables first.")
    return url, token


def upload_file(local_path: Path, remote_path: str, chunk_mb: int = 16) -> None:
    url_base, token = _get_env()
    ctx = _build_ssl_context()
    remote_path = remote_path.lstrip("/")
    raw = local_path.read_bytes()
    chunk_bytes = chunk_mb * 1024 * 1024

    if len(raw) <= chunk_bytes:
        payload = json.dumps({
            "type": "file",
            "format": "base64",
            "content": base64.b64encode(raw).decode("ascii"),
        }).encode("utf-8")
        req = urllib.request.Request(
            f"{url_base}/api/contents/{remote_path}",
            data=payload,
            method="PUT",
            headers={"X-Colab-Runtime-Proxy-Token": token, "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, context=ctx, timeout=120) as resp:
            print(f"Uploaded {local_path.name} ({len(raw):,} B) -> /{remote_path} [HTTP {resp.status}]")
        return

    total_chunks = (len(raw) + chunk_bytes - 1) // chunk_bytes
    for idx in range(total_chunks):
        piece = raw[idx * chunk_bytes : (idx + 1) * chunk_bytes]
        chunk_num = -1 if idx == total_chunks - 1 else (idx + 1)
        payload = json.dumps({
            "type": "file",
            "format": "base64",
            "content": base64.b64encode(piece).decode("ascii"),
            "chunk": chunk_num,
        }).encode("utf-8")
        req = urllib.request.Request(
            f"{url_base}/api/contents/{remote_path}",
            data=payload,
            method="PUT",
            headers={"X-Colab-Runtime-Proxy-Token": token, "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, context=ctx, timeout=120) as resp:
            print(f"Uploaded chunk {idx + 1}/{total_chunks} ({len(piece):,} B) [HTTP {resp.status}]")


def download_file(
    remote_path: str,
    local_path: Path,
    chunk_mb: int = 2,
    max_retries: int = 25,
    expected_sha256: str = "",
) -> None:
    url_base, token = _get_env()
    ctx = _build_ssl_context()
    remote_path = remote_path.lstrip("/")
    url = f"{url_base}/files/{remote_path}"

    # Probe total size via HEAD or 1-byte Range request
    probe_req = urllib.request.Request(
        url,
        headers={"X-Colab-Runtime-Proxy-Token": token, "Range": "bytes=0-0"},
    )
    with urllib.request.urlopen(probe_req, context=ctx, timeout=60) as resp:
        cr = resp.headers.get("Content-Range", "")
        if "/" not in cr:
            raise RuntimeError(f"Server did not return Content-Range header: {cr!r}")
        total_size = int(cr.split("/")[-1])

    part_path = local_path.with_suffix(local_path.suffix + ".part")
    local_path.parent.mkdir(parents=True, exist_ok=True)
    offset = part_path.stat().st_size if part_path.exists() else 0
    chunk_bytes = chunk_mb * 1024 * 1024
    t0 = time.monotonic()

    with open(part_path, "ab") as f:
        while offset < total_size:
            end = min(total_size - 1, offset + chunk_bytes - 1)
            ok = False
            for attempt in range(1, max_retries + 1):
                try:
                    req = urllib.request.Request(
                        url,
                        headers={
                            "X-Colab-Runtime-Proxy-Token": token,
                            "Range": f"bytes={offset}-{end}",
                        },
                    )
                    with urllib.request.urlopen(req, context=ctx, timeout=60) as resp:
                        data = resp.read()
                    if len(data) != (end - offset + 1):
                        raise IOError(f"Short read: got {len(data)}, expected {end - offset + 1}")
                    f.write(data)
                    f.flush()
                    offset += len(data)
                    ok = True
                    break
                except Exception as exc:
                    wait = min(10.0, 0.5 * attempt)
                    print(f"Retry {attempt}/{max_retries} at byte {offset:,}: {exc}", flush=True)
                    time.sleep(wait)
            if not ok:
                raise RuntimeError(f"Download aborted at byte {offset:,}/{total_size:,}")
            pct = 100.0 * offset / max(1, total_size)
            print(f"Downloaded {offset:,}/{total_size:,} B ({pct:.1f}%) in {time.monotonic() - t0:.1f}s", flush=True)

    part_path.replace(local_path)
    actual_sha = hashlib.sha256(local_path.read_bytes()).hexdigest()
    print(f"Saved {local_path} | SHA-256: {actual_sha}")
    if expected_sha256:
        if actual_sha.lower() != expected_sha256.lower():
            raise SystemExit(f"SHA-256 MISMATCH: expected {expected_sha256}, got {actual_sha}")
        print("SHA-256 verified OK.")


def main() -> None:
    ap = argparse.ArgumentParser(description="Colab MCP runtime proxy file transfer helper")
    sub = ap.add_subparsers(dest="cmd", required=True)

    up = sub.add_parser("upload", help="Upload a local file to Colab runtime")
    up.add_argument("local_path", type=Path)
    up.add_argument("remote_path", type=str, help="Absolute path without leading slash, e.g. content/train.py")
    up.add_argument("--chunk-mb", type=int, default=16)

    dl = sub.add_parser("download", help="Resumable Range download from Colab runtime")
    dl.add_argument("remote_path", type=str, help="Absolute path without leading slash, e.g. content/results.zip")
    dl.add_argument("local_path", type=Path)
    dl.add_argument("--chunk-mb", type=int, default=2)
    dl.add_argument("--max-retries", type=int, default=25)
    dl.add_argument("--sha256", type=str, default="")

    args = ap.parse_args()
    if args.cmd == "upload":
        upload_file(args.local_path, args.remote_path, chunk_mb=args.chunk_mb)
    else:
        download_file(
            args.remote_path,
            args.local_path,
            chunk_mb=args.chunk_mb,
            max_retries=args.max_retries,
            expected_sha256=args.sha256,
        )


if __name__ == "__main__":
    main()
