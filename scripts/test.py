"""Exercise the real HTML with all remote calls intercepted."""
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

html = Path("index.html").read_bytes()
assert b"sb_secret_" not in html and b"service_role" not in html
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"))
    for host, prod in [("preview.vercel.app", False), ("fluid-tracker-xi.vercel.app.evil.invalid", False),
                       ("fluid-tracker-xi.vercel.app", True), ("fluid-tracker-molly-mocus-projects.vercel.app", True)]:
        url = "https://" + host + "/"
        page = browser.new_page(viewport={"width": 390, "height": 844})
        errors, calls = [], []
        page.on("pageerror", lambda error: errors.append(str(error)))

        def intercept(route):
            if route.request.url == url:
                route.fulfill(content_type="text/html", body=html)
            else:
                calls.append(route.request.url.split("?")[0])
                route.abort()

        page.route("**/*", intercept)
        page.goto(url)
        page.locator("#authGate").wait_for(timeout=5000)
        assert page.title() == "Flow" and page.locator("#appMain").is_hidden()
        assert page.locator("#googleLogin").is_enabled() == prod
        assert page.evaluate("production") == prod
        assert page.evaluate("SB") == ("https://wqbunsdmvloaeflaeovq.supabase.co" if prod else "https://offline.invalid")
        assert page.evaluate("""() => [
          amount({kind:'meal',porridge:20,milk:30,water:10,flush:5,medWater:5}),
          amount({kind:'iv',actual:50,ivFlush:5}),
          amount({kind:'out',outVol:60}),
          amount({kind:'out',accuracy:'Chưa đo'}),
          amount({kind:'stool'}),
          validImport({kind:'out',id:'x',when:'2026-01-01',outVol:-1})
        ]""") == [70, 55, 60, None, None, False]
        assert not errors and not calls, (errors, calls)
        page.close()
    browser.close()
print("OK: production aliases, preview isolation, login gate, volumes and import")
