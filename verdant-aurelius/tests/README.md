Automated UI testing

This directory contains end-to-end UI tests and simple performance benchmarks.

Prerequisites:
- Run the development server: `uvicorn ui.server:app --host 127.0.0.1 --port 8001 --reload`
- Install testing dependencies: `pip install pytest pytest-playwright requests`
- Install Playwright browsers: `playwright install --with-deps chromium`

Running locally:

OPENROUTER_API_KEY=sk-... DEFAULT_MODEL=kimi/k2 UVICORN_HOST=127.0.0.1 UVICORN_PORT=8001 pytest -q tests/ui

Notes:
- Some tests are skipped if OPENROUTER_API_KEY is not set.
- Performance thresholds are conservative and can be tightened after optimization.
