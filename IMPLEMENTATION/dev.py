"""Launch the local backend and UI together. Run with uv run --locked python dev.py a."""

import argparse
import hashlib
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import ProxyHandler, build_opener

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
HOST = "127.0.0.1"
MODES = {"all": 0, "a": 1, "b": 2, "c": 3}


def ensure_web():
    node, npm = shutil.which("node"), shutil.which("npm")
    if not node or not npm:
        sys.exit("请安装 Node.js 22.12 或更高版本及 npm。")
    version = subprocess.check_output([node, "-p", "process.versions.node"], text=True).strip()
    if tuple(map(int, version.split(".")[:2])) < (22, 12):
        sys.exit(f"当前 Node.js 为 {version}，请升级至 22.12 或更高版本。")
    marker = WEB / "node_modules/.leaseguard"
    vite = WEB / "node_modules/vite/bin/vite.js"
    if os.getenv("LG_E2E") == "1":  # Playwright already runs inside this node_modules.
        return [node, str(vite)]
    signature = hashlib.sha256(
        (WEB / "package-lock.json").read_bytes() + (WEB / "package.json").read_bytes()
    ).hexdigest()
    # An OS-held lock is released even if a first install is interrupted.
    lock = ROOT / ".data/npm.lock"
    lock.parent.mkdir(exist_ok=True)
    with lock.open("a+b") as handle:
        if os.name == "nt":
            import msvcrt

            handle.seek(0)
            for _ in range(120):
                try:
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError:
                    time.sleep(1)
            else:
                sys.exit("另一个窗口正在安装依赖，请稍后重试。")
        else:
            import fcntl

            fcntl.flock(handle, fcntl.LOCK_EX)
        if not vite.exists() or not marker.exists() or marker.read_text() != signature:
            subprocess.run(
                [npm, "ci", "--ignore-scripts", "--no-audit", "--no-fund"], cwd=WEB, check=True
            )
            marker.write_text(signature)
    return [node, str(vite)]


def wait_api(url, server):
    http = build_opener(ProxyHandler({}))
    for _ in range(100):
        if server.poll() is not None:
            break
        try:
            with http.open(f"{url}/api/v1/info", timeout=1):
                return
        except OSError:
            time.sleep(0.15)
    sys.exit("后端未能启动，请检查上方错误。")


def main():
    parser = argparse.ArgumentParser(description="LeaseGuard 本机合成数据原型")
    parser.add_argument("mode", choices=MODES, nargs="?", default="all")
    mode = parser.parse_args().mode
    api, ui = 8010 + MODES[mode], 5170 + MODES[mode]
    for port in (api, ui):
        with socket.socket() as sock:
            if sock.connect_ex((HOST, port)) == 0:
                sys.exit(f"端口 {port} 已占用，请先关闭对应服务或选择其他模式。")
    vite = ensure_web()
    env = dict(os.environ, LG_MODE=mode, LG_API_PORT=str(api))
    processes = []
    try:
        backend = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "leaseguard.app:factory",
                "--factory",
                "--host",
                HOST,
                "--port",
                str(api),
            ],
            cwd=ROOT,
            env=env,
        )
        processes.append(backend)
        wait_api(f"http://{HOST}:{api}", backend)
        processes.append(
            subprocess.Popen(
                [*vite, "--host", HOST, "--port", str(ui), "--strictPort"], cwd=WEB, env=env
            )
        )
        print(
            f"LeaseGuard [{mode}]  http://{HOST}:{ui}   接口 http://{HOST}:{api}/docs", flush=True
        )
        while all(child.poll() is None for child in processes):
            time.sleep(0.4)
        sys.exit("服务退出，请检查上方日志。")
    except KeyboardInterrupt:
        pass
    finally:
        for child in reversed(processes):
            if child.poll() is None:
                child.terminate()
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


def shutdown(signum, frame):
    # Both the terminal/process group and uv may forward the same stop signal.
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    raise KeyboardInterrupt


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)
    main()
