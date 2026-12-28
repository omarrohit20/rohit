"""Start the Market Lab chart server (server.py) in the background, once, with Market Lab's own Python."""
import os
import socket
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ML = Path(os.environ.get("MARKETLAB_DIR") or HERE.parents[1] / "market-lab")
PORT = int(os.environ.get("MLCHART_PORT", "8811"))
URL = f"http://localhost:{PORT}"
_LAST_CHECK = [0.0]


def _listening():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", PORT)) == 0


def ensure_server():
    """True when the chart server is up (starting it if needed). Checked at most every 10 s."""
    now = time.time()
    if now - _LAST_CHECK[0] < 10:
        return True
    _LAST_CHECK[0] = now
    if _listening():
        return True
    py = ML / ".venv" / "Scripts" / "python.exe"
    if not py.exists():
        py = ML / ".venv" / "bin" / "python"
    if not py.exists():
        print(f"mlchart: Market Lab's Python not found in {ML / '.venv'}; run market-lab\\install.bat")
        return False
    env = dict(os.environ, PYTHONUTF8="1", MARKETLAB_DIR=str(ML), MLCHART_PORT=str(PORT))
    flags = 0
    if os.name == "nt":
        flags = subprocess.CREATE_NEW_PROCESS_GROUP | getattr(subprocess, "DETACHED_PROCESS", 0)
    log = open(HERE / "server.log", "ab")
    subprocess.Popen([str(py), "-u", str(HERE / "server.py")], cwd=str(ML), env=env,
                     stdout=log, stderr=log, stdin=subprocess.DEVNULL, creationflags=flags)
    return True
