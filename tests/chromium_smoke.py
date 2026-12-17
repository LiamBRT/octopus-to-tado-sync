from playwright.sync_api import sync_playwright


with sync_playwright() as playwright:
    with playwright.chromium.launch() as browser:
        page = browser.new_page()
        page.goto("data:text/html,<title>Chromium ready</title>")
        assert page.title() == "Chromium ready"
print("Chromium launch and page check passed")
