"""Loopback-only positive and negative controls for the HTTP switch."""

import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine import Settings, render, view_html


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.hit.set()
        self.send_response(204)
        self.end_headers()


if __name__ == "__main__":
    with (
        HTTPServer(("127.0.0.1", 0), Handler) as server,
        tempfile.TemporaryDirectory() as tmp,
    ):
        server.hit = threading.Event()
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            page = Path(tmp) / "local.html"
            page.write_text(
                f'<img src="http://127.0.0.1:{server.server_port}/test">',
                encoding="utf8",
            )
            for restricted in (True, False):
                server.hit.clear()
                render(page, tmp, Settings(160, 120, 1, offline=restricted), True)
                assert server.hit.is_set() == (not restricted)
                print("restricted", restricted, "request received", server.hit.is_set())
                server.hit.clear()
                stop = threading.Event()

                def inspect_window(tab):
                    tab.wait_for_load_state("load")
                    elapsed = tab.evaluate("""async () => {
                      const start = performance.now();
                      await new Promise(resolve => requestAnimationFrame(()=>requestAnimationFrame(resolve)));
                      return performance.now()-start;
                    }""")
                    assert elapsed > 0 and tab.viewport_size is None
                    assert server.hit.is_set() == (not restricted)
                    print("viewer", restricted, "elapsed", elapsed)
                    stop.set()

                view_html(
                    page,
                    Settings(browser="msedge", offline=restricted),
                    stop,
                    ready=inspect_window,
                )
                assert stop.is_set()
        finally:
            server.shutdown()
            thread.join()
