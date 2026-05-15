"""
conftest.py — Shared fixtures and configuration for the momo search test suite.

Key decisions:
- We use a single browser instance per session and a fresh page per test.
  This balances speed (no browser relaunch per test) with isolation (clean
  page state prevents cross-test pollution like cookies or cached navigation).
- Viewport is set to 1280×800, the most common desktop breakpoint.
- A generous default_navigation_timeout (30 s) and default_timeout (15 s)
  account for the live site's variable latency without masking real hangs.
- The `--headless` CLI flag lets CI run silently; default is headed so a
  human reviewer can watch during the demo presentation.
"""

import os
import pytest
from playwright.sync_api import sync_playwright, Browser, BrowserContext, Page


# ---------------------------------------------------------------------------
# CLI options
# ---------------------------------------------------------------------------

def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--headless",
        action="store_true",
        default=False,
        help="Run Playwright in headless mode (default: headed)",
    )


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

BASE_URL = "https://www.momoshop.com.tw"
VIEWPORT = {"width": 1280, "height": 800}
# Allows Playwright's slow-mo to be set via environment variable for debugging.
SLOW_MO = int(os.environ.get("SLOW_MO", "0"))


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def browser_instance(request: pytest.FixtureRequest):
    """
    Launch a single Chromium browser for the entire test session.
    Chromium is chosen because it is the default Playwright browser and
    closely mirrors Chrome, the dominant browser in Taiwan.
    """
    headless: bool = request.config.getoption("--headless")
    with sync_playwright() as p:
        browser: Browser = p.chromium.launch(headless=headless, slow_mo=SLOW_MO)
        yield browser
        browser.close()


@pytest.fixture(scope="function")
def context(browser_instance: Browser):
    """
    A fresh BrowserContext per test.  BrowserContext = isolated cookie jar,
    local storage, and network session.  This ensures tests cannot bleed
    state into one another (e.g. search history cookies influencing
    autocomplete suggestions).
    """
    ctx: BrowserContext = browser_instance.new_context(
        viewport=VIEWPORT,
        locale="zh-TW",           # Match the site's expected locale
        timezone_id="Asia/Taipei",
    )
    ctx.set_default_timeout(15_000)               # 15 s for all locator waits
    ctx.set_default_navigation_timeout(30_000)    # 30 s for page loads
    yield ctx
    ctx.close()


@pytest.fixture(scope="function")
def page(context: BrowserContext):
    """
    One Page per test, opened inside the isolated context.
    Tests receive this fixture and never need to manage lifecycle themselves.
    """
    p: Page = context.new_page()
    yield p
    p.close()


@pytest.fixture(scope="function")
def home_page(page: Page):
    """
    Navigate to the momo home page before the test begins.
    Returns the Page so tests can start interacting immediately.
    """
    from pages.search_page import SearchPage
    page.goto(BASE_URL, wait_until="domcontentloaded")
    SearchPage(page).dismiss_popup_if_present(timeout=5_000)
    return page
