from __future__ import annotations

import json
import socket
import subprocess
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
MODEL_PATH = str(REPO_ROOT / "gemma3_tda_model_q4_k_m.gguf")


def _llama_cpp_available() -> bool:
    try:
        import llama_cpp  # noqa: F401
        return True
    except ImportError:
        return False


def _wait_for_port(host: str, port: int, timeout: float = 10.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            s.settimeout(0.5)
            s.connect((host, port))
            return True
        except OSError:
            time.sleep(0.2)
        finally:
            s.close()
    return False


def main() -> int:
    if not _llama_cpp_available():
        print(
            "SKIP: llama-cpp-python is not installed. "
            "Install it (pip install llama-cpp-python) to run the live chat server smoke test."
        )
        # Still verify that the CLI fails with a clear error message
        cmd = [
            PY,
            str(REPO_ROOT / "materials_lab_cli.py"),
            "lab",
            "chat",
            "--server",
            "--port",
            "18081",
            "--model",
            MODEL_PATH,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        combined = (proc.stdout or "") + (proc.stderr or "")
        if "llama-cpp-python" in combined or "llama.cpp" in combined:
            print("OK — dependency error message is clear")
            return 0
        print("ERROR: expected dependency error message not found", file=sys.stderr)
        return 1

    port = 18080
    cmd = [
        PY,
        str(REPO_ROOT / "materials_lab_cli.py"),
        "lab",
        "chat",
        "--server",
        "--port",
        str(port),
        "--model",
        MODEL_PATH,
    ]

    print(f"Starting chat server: {' '.join(cmd)}")
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    try:
        if not _wait_for_port("127.0.0.1", port, timeout=15.0):
            print("ERROR: chat server did not start within timeout", file=sys.stderr)
            return 1

        print(f"Server is up on port {port}")

        # Minimal smoke payload expected by CLI chat server
        payload = {"prompt": "ping"}
        import urllib.request
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            body = resp.read().decode("utf-8")
            status = resp.status

        print(f"POST /chat -> {status}")
        print(f"Body: {body}")

        if status in (405, 501):
            print(f"ERROR: server returned {status} (Method Not Allowed / Not Implemented)", file=sys.stderr)
            return 1

        data = json.loads(body)
        if "response" not in data:
            print("ERROR: response JSON missing 'response' key", file=sys.stderr)
            return 1

        print("OK — /chat endpoint responded with a 'response' field")
        return 0

    except Exception as exc:
        print(f"ERROR: smoke test failed: {exc}", file=sys.stderr)
        return 1
    finally:
        print("Stopping chat server...")
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)


if __name__ == "__main__":
    raise SystemExit(main())
