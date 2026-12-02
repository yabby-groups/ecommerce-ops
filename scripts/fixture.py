from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from ecommerce_ops.local import ROOT


if __name__ == "__main__":
    handler = partial(SimpleHTTPRequestHandler, directory=ROOT / "tests")
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        print(f"http://127.0.0.1:{server.server_port}/fixture.html", flush=True)
        server.serve_forever()
