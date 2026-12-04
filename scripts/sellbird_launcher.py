"""One-click Windows launcher for SellBird full setup & dashboard."""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path


def _project_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def _run(cmd: list[str], cwd: Path, check: bool = True) -> subprocess.CompletedProcess:
    print(f"> {' '.join(cmd)}")
    return subprocess.run(cmd, cwd=str(cwd), check=check)


def _port_open(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((host, port)) == 0


def _ensure_venv(root: Path) -> Path:
    venv_python = root / ".venv" / "Scripts" / "python.exe"
    venv_pip = root / ".venv" / "Scripts" / "pip.exe"
    venv_sellbird = root / ".venv" / "Scripts" / "sellbird.exe"
    if venv_python.exists() and venv_sellbird.exists():
        print("[OK] Virtual environment already exists.")
        return venv_sellbird

    sys_python = shutil.which("python") or shutil.which("py")
    if not sys_python:
        raise RuntimeError(
            "Python 3.11+ was not found on PATH. Install Python and re-run."
        )
    print("[1/4] Creating .venv...")
    _run([sys_python, "-m", "venv", ".venv"], root)
    print("[2/4] Installing SellBird dependencies...")
    _run([str(venv_pip), "install", "-e", "."], root)
    return venv_sellbird


def _ensure_env(root: Path) -> None:
    env_file = root / ".env"
    example_file = root / ".env.example"
    if env_file.exists():
        print("[OK] .env already exists.")
        return
    if example_file.exists():
        shutil.copy2(example_file, env_file)
        print("[OK] Created .env from .env.example.")


def _ensure_ollama(root: Path) -> None:
    try:
        urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=1.5)
        print("[OK] Ollama is running.")
        return
    except Exception:
        pass
    ollama_exe = shutil.which("ollama")
    if not ollama_exe:
        print("[INFO] Ollama not found on PATH (optional, only needed for `sellbird run`).")
        return
    print("[INFO] Starting Ollama in the background...")
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    subprocess.Popen(
        [ollama_exe, "serve"],
        cwd=str(root),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=creationflags,
    )


def main() -> int:
    root = _project_root()
    os.chdir(root)
    print("========================================")
    print("  SellBird Full Setup & Launcher")
    print(f"  Folder: {root}")
    print("========================================\n")

    try:
        sellbird_exe = _ensure_venv(root)
        _ensure_env(root)

        print("[3/4] Confirming free signals...")
        _run([str(sellbird_exe), "signals", "--confirm", "free"], root, check=False)

        _ensure_ollama(root)

        print("[4/4] Starting SellBird dashboard on http://127.0.0.1:5555 ...")
        proc = subprocess.Popen([str(sellbird_exe), "dashboard"], cwd=str(root))

        for _ in range(30):
            if _port_open("127.0.0.1", 5555):
                break
            if proc.poll() is not None:
                raise RuntimeError("Dashboard exited unexpectedly.")
            time.sleep(0.5)

        res = subprocess.run(
            [str(sellbird_exe), "dashboard", "--url"],
            cwd=str(root),
            capture_output=True,
            text=True,
        )
        url = ""
        for line in (res.stdout or "").splitlines():
            line = line.strip()
            if line.startswith("http://127.0.0.1:5555"):
                url = line
                break
        if url:
            print(f"\nOpening browser: {url}")
            webbrowser.open(url)

        print("\nSellBird is running. Press Ctrl+C or close this window to stop.")
        return proc.wait()
    except KeyboardInterrupt:
        print("\nStopped by user.")
        return 0
    except Exception as exc:
        print(f"\n[ERROR] {exc}")
        input("\nPress Enter to exit...")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
