from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
VENV = ROOT / ".venv"
PORT = int(os.environ.get("GEOFLEET_PORT", "8000"))
HOST = os.environ.get("GEOFLEET_HOST", "127.0.0.1")
START_URL = f"http://{HOST}:{PORT}/registro"
HEALTH_URL = f"http://{HOST}:{PORT}/api/health"


def main() -> int:
    os.chdir(ROOT)
    detached = "--detached" in sys.argv
    python = ensure_runtime()

    if is_server_running():
        open_browser()
        print("GeoFleet ya estaba abierto. Se abrio el registro en el navegador.")
        return 0

    if detached:
        log_dir = ROOT / "data" / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = (log_dir / "geofleet-server.log").open("a", encoding="utf-8")
        server = subprocess.Popen(
            [
                str(python),
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                HOST,
                "--port",
                str(PORT),
            ],
            cwd=ROOT,
            stdout=log_file,
            stderr=log_file,
            start_new_session=True,
        )
        wait_for_server(server)
        open_browser()
        print("GeoFleet esta abierto en el navegador.")
        return 0

    print("Iniciando GeoFleet...")
    server = subprocess.Popen(
        [
            str(python),
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            HOST,
            "--port",
            str(PORT),
        ],
        cwd=ROOT,
    )

    try:
        wait_for_server(server)
        open_browser()
        print("GeoFleet esta listo. Puedes usar la ventana del navegador.")
        print("Cierra esta ventana solo cuando ya no se vaya a usar GeoFleet.")
        server.wait()
    except KeyboardInterrupt:
        print("\nCerrando GeoFleet...")
        server.terminate()
    finally:
        if server.poll() is None:
            server.terminate()
    return 0


def ensure_runtime() -> Path:
    if sys.platform.startswith("win"):
        python = VENV / "Scripts" / "python.exe"
    else:
        python = VENV / "bin" / "python"

    requirements_marker = VENV / ".geofleet-deps-ok"
    if python.exists() and requirements_marker.exists():
        return python

    print("Preparando GeoFleet por primera vez. Esto puede tardar unos minutos...")
    if not python.exists():
        subprocess.check_call([sys.executable, "-m", "venv", str(VENV)], cwd=ROOT)

    subprocess.check_call([str(python), "-m", "pip", "install", "-r", "requirements.txt"], cwd=ROOT)
    requirements_marker.write_text("ok\n", encoding="utf-8")
    return python


def is_server_running() -> bool:
    try:
        with urllib.request.urlopen(HEALTH_URL, timeout=1.5) as response:
            return response.status == 200
    except Exception:
        return False


def wait_for_server(server: subprocess.Popen, timeout: int = 45) -> None:
    start = time.time()
    while time.time() - start < timeout:
        if server.poll() is not None:
            raise RuntimeError("GeoFleet no pudo iniciar.")
        if is_server_running():
            return
        time.sleep(0.4)
    raise TimeoutError("GeoFleet tardo demasiado en iniciar.")


def open_browser() -> None:
    webbrowser.open(START_URL)


def port_available() -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        return sock.connect_ex((HOST, PORT)) != 0


if __name__ == "__main__":
    raise SystemExit(main())
