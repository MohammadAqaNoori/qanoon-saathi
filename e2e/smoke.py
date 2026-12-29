"""Browser smoke test: logs in with the demo accounts and opens every main screen,
failing on any JavaScript error or failed API call.

Setup (once):  pip install playwright && python -m playwright install chromium
Run, with the app and the seeded demo data up:  python e2e/smoke.py [http://localhost:5173]
"""
import sys
from playwright.sync_api import sync_playwright

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:5173").rstrip("/")
PASSWORD = "DemoPass#2026"  # see scripts/seed_demo.py if you changed it
ACCOUNTS = {
    "citizen@qanoon.demo": ["/app", "/app/laws", "/app/lawyers", "/app/cases", "/app/documents", "/app/complaints",
                            "/app/judgments", "/app/rights", "/app/ask", "/app/profile"],
    "admin@qanoon.demo": ["/app", "/app/admin/lawyers", "/app/admin/users", "/app/admin/laws", "/app/admin/judgments",
                          "/app/admin/answers", "/app/admin/audit"],
}


def main() -> int:
    problems: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for email, paths in ACCOUNTS.items():
            page = browser.new_page()
            page.on("pageerror", lambda e, em=email: problems.append(f"{em}: JS error {e}"))
            page.on("response", lambda r, em=email: problems.append(f"{em}: {r.status} {r.url}") if r.status >= 500 or (r.status == 404 and "/api/" in r.url) else None)
            page.goto(f"{BASE}/login")
            page.fill("input[type=email]", email)
            page.fill("input[type=password]", PASSWORD)
            page.click("button[type=submit]")
            page.wait_for_url("**/app**", timeout=10000)
            for path in paths:
                page.goto(BASE + path)
                page.wait_for_load_state("networkidle")
                if page.locator("text=Something went wrong").count():
                    problems.append(f"{email}: error screen on {path}")
                print("ok  ", email, path)
            page.close()
        browser.close()
    for x in problems:
        print("FAIL", x)
    print("\nSmoke test", "FAILED" if problems else "passed")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
