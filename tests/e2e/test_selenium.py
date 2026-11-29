"""End-to-end browser tests with Selenium (headless Chrome).

Run locally:  pytest -m e2e
They are skipped automatically if Selenium is not installed.
"""
import threading
from datetime import date

import pytest

selenium = pytest.importorskip("selenium")
from selenium import webdriver  # noqa: E402
from selenium.webdriver.common.by import By  # noqa: E402
from selenium.webdriver.support import expected_conditions as EC  # noqa: E402
from selenium.webdriver.support.ui import Select, WebDriverWait  # noqa: E402
from werkzeug.serving import make_server  # noqa: E402

from app import create_app  # noqa: E402
from app.db import Database  # noqa: E402

pytestmark = pytest.mark.e2e


@pytest.fixture(scope="module")
def base_url(tmp_path_factory):
    """Start the real app on a free port in a background thread."""
    Database.reset()
    app = create_app({"DATABASE": str(tmp_path_factory.mktemp("e2e") / "e2e.db")})
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    Database.reset()


@pytest.fixture(scope="module")
def browser():
    options = webdriver.ChromeOptions()
    for arg in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage",
                "--window-size=1280,900"):
        options.add_argument(arg)
    driver = webdriver.Chrome(options=options)  # Selenium Manager finds the driver
    driver.implicitly_wait(5)
    yield driver
    driver.quit()


def submit(browser, button_id):
    """Click a submit button and wait until the next page has loaded."""
    old_page = browser.find_element(By.TAG_NAME, "html")
    browser.find_element(By.ID, button_id).click()
    WebDriverWait(browser, 10).until(EC.staleness_of(old_page))


def flash_text(browser):
    return " ".join(e.text for e in browser.find_elements(By.CSS_SELECTOR, ".flash"))


def bill_rows(browser):
    """{name: [meals, cost, deposit, balance]} read from the bill table cells."""
    rows = {}
    for tr in browser.find_elements(By.CSS_SELECTOR, "#bill-table tbody tr"):
        cells = [td.text for td in tr.find_elements(By.TAG_NAME, "td")]
        rows[cells[1]] = cells[2:]
    return rows


def add_member(browser, base_url, name, room, phone):
    browser.get(base_url + "/members/")
    browser.find_element(By.ID, "name").send_keys(name)
    browser.find_element(By.ID, "room").send_keys(room)
    browser.find_element(By.ID, "phone").send_keys(phone)
    submit(browser, "add-member")


def test_dashboard_opens(browser, base_url):
    browser.get(base_url)
    assert "MealMate" in browser.title
    assert browser.find_element(By.TAG_NAME, "h1").text == "Dashboard"


def test_add_member_shows_in_table(browser, base_url):
    add_member(browser, base_url, "Mahi", "214", "01712345678")
    assert "Added Mahi" in flash_text(browser)
    assert "Mahi" in browser.find_element(By.ID, "members-table").text


def test_invalid_phone_shows_error(browser, base_url):
    add_member(browser, base_url, "Bad", "1", "12345")
    assert "11-digit" in flash_text(browser)


def test_month_flow_gives_correct_bill(browser, base_url):
    add_member(browser, base_url, "Tanvir", "215", "01812345678")
    today = date.today()

    # Meals: Mahi 3, Tanvir 1
    browser.get(base_url + "/meals/")
    for member_id, count in ((1, "3"), (2, "1")):
        box = browser.find_element(By.ID, f"count_{member_id}")
        box.clear()
        box.send_keys(count)
    submit(browser, "save-meals")
    assert "Meals saved" in flash_text(browser)

    # Bazar: 400 Tk  -> meal rate 100
    browser.get(base_url + "/expenses/")
    browser.find_element(By.ID, "item").send_keys("Rice and dal")
    browser.find_element(By.ID, "amount").send_keys("400")
    submit(browser, "add-expense")
    assert browser.find_element(By.ID, "expense-total").text == "400.00"

    # Deposit 500 Tk from Mahi with bKash
    browser.get(base_url + "/deposits/")
    Select(browser.find_element(By.ID, "deposit-member")).select_by_index(0)
    browser.find_element(By.ID, "deposit-amount").send_keys("500")
    Select(browser.find_element(By.ID, "deposit-method")).select_by_value("bkash")
    submit(browser, "add-deposit")
    assert "Deposit saved" in flash_text(browser)

    # Billing
    browser.get(f"{base_url}/billing/?month={today:%Y-%m}")
    assert browser.find_element(By.ID, "meal-rate").text == "100.00 Tk"
    assert bill_rows(browser) == {"Mahi": ["3", "300.00", "500.00", "200.00"],
                                  "Tanvir": ["1", "100.00", "0.00", "-100.00"]}

    # Switch the billing strategy in the UI
    Select(browser.find_element(By.ID, "billing-method")).select_by_value("equal")
    submit(browser, "show-bill")
    assert bill_rows(browser)["Mahi"] == ["3", "200.00", "500.00", "300.00"]
