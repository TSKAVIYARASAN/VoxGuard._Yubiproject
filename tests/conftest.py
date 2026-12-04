import json
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest
import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from voxguard.api import create_app  # noqa: E402
from voxguard.models import CallIn  # noqa: E402
from voxguard.pipeline import Auditor  # noqa: E402


@pytest.fixture(scope="session")
def auditor():
    return Auditor()


@pytest.fixture
def run(auditor):
    def _run(*agent, customer="I need help", call_id="C1"):
        turns = [{"speaker": "customer", "text": customer}] + [{"speaker": "agent", "text": t} for t in agent]
        return auditor.audit(CallIn(call_id=call_id, agent_id="A1", customer_id="U1", transcript=turns))
    return _run


@pytest.fixture
def server(tmp_path, auditor):
    """A real uvicorn server on a free port, so integration tests go over HTTP."""
    app = create_app(f"sqlite:///{tmp_path / 'test.db'}", auditor)
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    instance = uvicorn.Server(uvicorn.Config(app, log_level="error"))
    thread = threading.Thread(target=instance.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()
    while not instance.started:
        time.sleep(0.01)
    base = f"http://127.0.0.1:{sock.getsockname()[1]}"

    def request(method, path, body=None, headers=None):
        data = body if isinstance(body, bytes) or body is None else json.dumps(body).encode()
        req = urllib.request.Request(base + path, data=data, method=method, headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                status, raw = response.status, response.read().decode()
        except urllib.error.HTTPError as error:
            status, raw = error.code, error.read().decode()
        return status, (json.loads(raw) if raw.startswith(("{", "[")) else raw)

    request.app = app
    yield request
    instance.should_exit = True
    thread.join(timeout=5)
