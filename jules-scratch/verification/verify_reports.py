from playwright.sync_api import sync_playwright

def run(playwright):
    browser = playwright.chromium.launch(headless=True)
    context = browser.new_context()
    page = context.new_page()

    # Navigate to the reports dashboard
    page.goto("http://localhost:8000/reportes/")

    # Click the link to the sales report
    page.get_by_role("link", name="Reporte de Ventas").click()

    # Wait for the page to load and take a screenshot
    page.wait_for_selector("h1")
    page.screenshot(path="jules-scratch/verification/verification.png")

    browser.close()

with sync_playwright() as playwright:
    run(playwright)