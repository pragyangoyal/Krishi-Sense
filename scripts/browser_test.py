"""Run Chrome against a temporary local database and the built frontend."""

import os
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

import uvicorn
from alembic import command
from alembic.config import Config

root = Path(__file__).resolve().parents[1]
os.chdir(root)
sys.path.insert(0, str(root))
if not (root / "frontend/dist/index.html").exists():
    sys.exit("Build the frontend before running this test.")

with tempfile.TemporaryDirectory() as tmp:
    os.environ.update(
        DATABASE_URL=f"sqlite:///{Path(tmp).as_posix()}/browser.db",
        COOKIE_SECURE="false",
        ALLOWED_HOSTS="127.0.0.1",
    )
    command.upgrade(Config("backend/alembic.ini"), "head")
    config = uvicorn.Config(
        "backend.main:app",
        host="127.0.0.1",
        port=0,
        proxy_headers=False,
        log_level="warning",
    )
    server = uvicorn.Server(config)
    with config.bind_socket() as sock:
        port = sock.getsockname()[1]
        os.environ["KRISHI_TEST_URL"] = f"http://127.0.0.1:{port}"
        worker = threading.Thread(target=server.run, kwargs={"sockets": [sock]})
        worker.start()
        try:
            for _ in range(200):
                if server.started:
                    break
                if not worker.is_alive():
                    sys.exit("Test server failed to start.")
                worker.join(0.05)
            else:
                sys.exit("Timed out waiting for the test server.")
            subprocess.run(
                [shutil.which("node") or "node", "frontend/tests/browser.cjs"],
                check=True,
            )
        finally:
            server.should_exit = True
            worker.join()
