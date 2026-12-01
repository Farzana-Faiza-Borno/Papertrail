"""Selenium UI tests. Skipped automatically if Chrome / Selenium is unavailable."""
import shutil
import socket
import threading
import time

import pytest

selenium = pytest.importorskip("selenium")
import uvicorn  # noqa: E402
from selenium import webdriver  # noqa: E402
from selenium.webdriver.common.by import By  # noqa: E402
from selenium.webdriver.support.ui import Select  # noqa: E402

from app.main import create_app  # noqa: E402

CHROME = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
pytestmark = pytest.mark.skipif(CHROME is None, reason="Chrome/Chromium not installed")


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def base_url():
    port = _free_port()
    server = uvicorn.Server(uvicorn.Config(create_app(":memory:"), port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(50):
        if server.started:
            break
        time.sleep(0.1)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=5)


@pytest.fixture
def browser():
    opts = webdriver.ChromeOptions()
    opts.binary_location = CHROME
    for arg in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage", "--window-size=1200,900"):
        opts.add_argument(arg)
    driver = webdriver.Chrome(options=opts)
    driver.implicitly_wait(3)
    yield driver
    driver.quit()


def _add_paper(browser, base_url, title):
    browser.get(base_url)
    browser.find_element(By.ID, "title").send_keys(title)
    browser.find_element(By.ID, "venue").send_keys("ICCIT 2026")
    browser.find_element(By.ID, "authors").send_keys("Borno, Sifat")
    browser.find_element(By.ID, "add-paper").click()


def test_add_paper_appears_in_list(browser, base_url):
    _add_paper(browser, base_url, "Selenium Paper")
    assert "Selenium Paper" in browser.find_element(By.TAG_NAME, "table").text


def test_change_status_and_add_deadline(browser, base_url):
    _add_paper(browser, base_url, "Workflow Paper")
    browser.find_elements(By.CSS_SELECTOR, ".paper-row a")[-1].click()
    Select(browser.find_element(By.ID, "status-select")).select_by_value("drafting")
    browser.find_element(By.ID, "change-status").click()
    assert browser.find_element(By.ID, "current-status").text == "drafting"
    assert "Status changed" in browser.find_element(By.ID, "notifications").text

    browser.find_element(By.ID, "deadline-label").send_keys("Full paper")
    browser.execute_script("document.getElementById('deadline-date').value='2026-12-20'")
    browser.find_element(By.ID, "add-deadline").click()
    assert "Full paper" in browser.find_element(By.CLASS_NAME, "deadline-item").text


def test_conference_watchlist_feeds_home_due_soon_panel(browser, base_url):
    from datetime import date, timedelta
    soon = (date.today() + timedelta(days=2)).isoformat()
    browser.get(base_url + "/conferences")
    browser.find_element(By.ID, "conf-name").send_keys("Selenium Conf")
    browser.execute_script(f"document.getElementById('conf-paper').value='{soon}'")
    browser.find_element(By.ID, "conf-interested").click()
    browser.find_element(By.ID, "add-conference").click()
    assert "Selenium Conf" in browser.find_element(By.ID, "conferences").text
    browser.get(base_url)
    assert "Selenium Conf" in browser.find_element(By.ID, "due-soon").text
