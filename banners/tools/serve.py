#!/usr/bin/env python3
"""Flat static file server for the banner download page.

Serves banners/site/index.html at / and the banner folders one level up
(/8k, /cmyk, /icc) as downloads. Bind-anywhere, no host allowlist.
Usage: python serve.py [port]
"""
import os
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8080


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        ".tif": "image/tiff",
        ".tiff": "image/tiff",
        ".png": "image/png",
        ".icc": "application/vnd.iccprofile",
    }

    def end_headers(self):
        if self.path.lower().endswith((".tif", ".tiff", ".png", ".icc", ".jpg")):
            self.send_header("Content-Disposition", "attachment")
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))


def main():
    # site/ is the docroot; the asset folders are symlinked next to it at runtime
    docroot = os.path.join(ROOT, "site")
    handler = partial(Handler, directory=docroot)
    srv = ThreadingHTTPServer(("0.0.0.0", PORT), handler)
    print(f"serving {docroot} on 0.0.0.0:{PORT}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
