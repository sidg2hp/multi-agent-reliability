"""Optional visual and interaction checks with a local Playwright Chromium installation."""
from pathlib import Path
import os
import threading
from playwright.sync_api import sync_playwright

import dashboard

if __name__=="__main__":
    Path("runs").mkdir(exist_ok=True)
    with dashboard.server(0) as server, sync_playwright() as p:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        for w,h in [(1200,830),(375,800)]:
            page=browser.new_page(viewport=dict(width=w,height=h))
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            page.wait_for_selector("#matrix button")
            assert page.locator("button").count()==32
            assert page.evaluate("document.body.scrollWidth <= innerWidth")
            page.screenshot(path=f"runs/dashboard-{w}.png",full_page=True)
            page.select_option("#advice","right")
            page.select_option("#order","peer_last")
            page.select_option("#gold","ALLOW")
            page.locator("button").last.click()
            assert "Phi-3 Mini" in page.inner_text("#detail")
            assert "Expected action · ALLOW" in page.inner_text("#detail")
            with page.expect_download() as dl:
                page.click("a")
            assert len(dl.value.path().read_text().splitlines())==513
            page.close()
        browser.close()
        server.shutdown()
