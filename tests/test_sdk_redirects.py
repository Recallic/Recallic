"""The Python SDK never follows a redirect, so X-API-Key only ever goes to base_url.

requests strips Authorization (not custom headers) on a cross-host redirect, so a 30x from the server, or from anyone
on the path of a plain http:// URL, would otherwise hand the key to the host in Location. Two local servers: the
first answers every request with a redirect to the second; the second records any request it gets.
"""
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from tests.conftest import ROOT

sys.path.insert(0, str(ROOT / "sdk" / "python"))
from recallic import Memory, RecallicError  # noqa: E402


def _serve(handler):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


@pytest.fixture
def servers():
    seen = []

    class Target(BaseHTTPRequestHandler):
        def _any(self):
            seen.append(dict(self.headers))
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"data": {}}')
        do_GET = do_POST = do_PUT = do_DELETE = _any

        def log_message(self, *a):
            pass

    target = _serve(Target)
    # "localhost" vs "127.0.0.1": a different host as far as requests is concerned.
    location = f"http://localhost:{target.server_address[1]}/memory/recall"

    def make_redirector(status):
        class Redirector(BaseHTTPRequestHandler):
            def _any(self):
                self.send_response(status)
                self.send_header("Location", location)
                self.send_header("Content-Length", "0")
                self.end_headers()
            do_GET = do_POST = do_PUT = do_DELETE = _any

            def log_message(self, *a):
                pass
        return Redirector

    made = []

    def redirector(status):
        srv = _serve(make_redirector(status))
        made.append(srv)
        return f"http://127.0.0.1:{srv.server_address[1]}"

    yield redirector, seen
    for srv in made + [target]:
        srv.shutdown()


@pytest.mark.parametrize("status", [301, 302, 303, 307, 308])
def test_redirect_is_refused_and_key_not_forwarded(servers, status):
    redirector, seen = servers
    mem = Memory(api_key="rx_test_secret", base_url=redirector(status), timeout=5)
    with pytest.raises(RecallicError) as err:
        mem.recall("where do I live?")
    assert err.value.status == status
    assert "localhost" in err.value.detail and "rx_test_secret" not in str(err.value)
    assert seen == []  # the redirect target never received a request, so never saw X-API-Key


def test_get_redirect_is_refused(servers):
    redirector, seen = servers
    mem = Memory(api_key="rx_test_secret", base_url=redirector(302), timeout=5)
    with pytest.raises(RecallicError):
        mem.export()
    assert seen == []
