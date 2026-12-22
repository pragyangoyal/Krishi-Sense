"""Run Chrome against a temporary local database and the built frontend."""

import os
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path
from unittest.mock import patch

import numpy as np
import uvicorn
from alembic import command
from alembic.config import Config

root = Path(__file__).resolve().parents[1]
os.chdir(root)
sys.path.insert(0, str(root))
if not (root / "frontend/dist/index.html").exists():
    sys.exit("Build the frontend before running this test.")


def satellite_fixture(_boundary, end, *, render_map):
    """Keep catalogue and COG requests out of the browser regression test."""
    from backend.satellite import map_png

    mean = 0.333 if end.day == 27 else 0.55
    pixels = np.array([[mean, np.nan], [np.nan, mean]])
    return {
        "source": "Test fixture",
        "scene_id": f"test-{end}",
        "acquired_at": f"{end}T05:50:00Z",
        "cloud_pct": 2,
        "ndvi": mean,
        "clear_pixels": 2,
        "total_pixels": 4,
        "clear_pct": 50,
        "pixel_size_m": 10,
        "crs": "EPSG:32643",
        "transform": [10, 0, 500000, 0, -10, 3500000],
    }, map_png(pixels, np.ones_like(pixels, dtype=bool))


with (
    tempfile.TemporaryDirectory() as tmp,
    patch("backend.satellite.observation", satellite_fixture),
):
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
