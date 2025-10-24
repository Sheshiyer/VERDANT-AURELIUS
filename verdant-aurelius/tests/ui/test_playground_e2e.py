import os
import time
import pytest

BASE_URL = f"http://{os.environ.get('UVICORN_HOST','127.0.0.1')}:{os.environ.get('UVICORN_PORT','8000')}"
DEFAULT_MODEL = os.environ.get('DEFAULT_MODEL', 'kimi/k2')
HAS_API_KEY = bool(os.environ.get('OPENROUTER_API_KEY'))

pytestmark = pytest.mark.skipif(not HAS_API_KEY, reason="Requires OPENROUTER_API_KEY configured")

@pytest.mark.parametrize("path", ["/", "/api/health", "/api/config"])
def test_server_endpoints_accessible(path):
    import requests
    r = requests.get(BASE_URL + path)
    assert r.status_code == 200

@pytest.mark.e2e
def test_ui_header_and_theme(page):
    page.goto(BASE_URL)
    # Header exists
    assert page.locator("header >> text=Verdant Aurelius").count() == 1
    # Toggle theme
    toggle = page.locator("#toggleTheme")
    before = page.evaluate("document.documentElement.getAttribute('data-theme')")
    toggle.click()
    after = page.evaluate("document.documentElement.getAttribute('data-theme')")
    assert before != after

@pytest.mark.e2e
def test_models_load_and_select(page):
    page.goto(BASE_URL)
    page.locator("#refreshModelsBtn").click()
    page.wait_for_timeout(1000)
    # At least one model should appear (depends on key and OpenRouter)
    count = page.locator("#modelSelect option").count()
    assert count >= 1

@pytest.mark.e2e
def test_chat_default_model(page):
    page.goto(BASE_URL)
    # Ensure prompt editor has content
    editor = page.locator("#promptEditor")
    editor.click()
    editor.type("Hello from automated test")
    # Do not select model explicitly, default should apply
    page.locator("#sendBtn").click()
    page.wait_for_timeout(1500)
    # Response should appear
    assert page.locator("#responsePreview").inner_text() != ""

@pytest.mark.e2e
def test_pipeline_execution(page):
    page.goto(BASE_URL)
    # Start pipeline without explicit model
    page.locator("#startPipeline").click()
    # Allow simulation to progress
    time.sleep(1.5)
    # Progress bar fill width should be > 0%
    width = page.evaluate("document.getElementById('barFill').style.width")
    assert width.endswith('%') and float(width.replace('%','')) > 0.0
