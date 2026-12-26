"""Smoke test the built site from its actual GitHub Pages subpath."""
from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copytree
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright

with TemporaryDirectory() as root:
    copytree("public", Path(root) / "regintel-ai")
    server = ThreadingHTTPServer(("127.0.0.1", 0), lambda *a, **k: SimpleHTTPRequestHandler(*a, directory=root, **k))
    Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            errors, missing = [], []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("response", lambda r: missing.append(r.url) if r.status >= 400 and r.url.startswith(base) and not r.url.endswith("/browser.json") else None)
            page.goto(base + "/regintel-ai/index.html")
            assert page.locator("#liveSearch").count() == 1
            assert page.locator("#policyText").count() == 1
            assert page.request.get(base + "/regintel-ai/runtime/vocab.txt").ok
            assert page.request.get(base + "/regintel-ai/runtime/model_quint8_avx2.onnx").ok
            page.locator('#liveSearch [name="query"]').fill("When do we notify customers of a security incident?")
            page.locator("#liveSearch").evaluate("(form) => form.requestSubmit()")
            page.locator("#liveHits blockquote").first.wait_for(timeout=120000)
            assert page.locator("#liveHits blockquote").count() == 5
            assert not errors and not missing, (errors, missing)
            browser.close()
    finally:
        server.shutdown()
