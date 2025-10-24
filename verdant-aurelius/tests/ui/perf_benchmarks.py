import os
import time
import requests

BASE_URL = f"http://{os.environ.get('UVICORN_HOST','127.0.0.1')}:{os.environ.get('UVICORN_PORT','8000')}"
DEFAULT_MODEL = os.environ.get('DEFAULT_MODEL', 'kimi/k2')
HAS_API_KEY = bool(os.environ.get('OPENROUTER_API_KEY'))


def benchmark_endpoint(path, attempts=3):
    times = []
    for _ in range(attempts):
        t0 = time.time()
        r = requests.get(BASE_URL + path)
        t1 = time.time()
        times.append(t1 - t0)
    return {
        'path': path,
        'avg_ms': sum(times)/len(times) * 1000,
        'min_ms': min(times) * 1000,
        'max_ms': max(times) * 1000,
    }


def test_perf_health():
    res = benchmark_endpoint('/api/health')
    assert res['avg_ms'] < 2000  # should be fast


def test_perf_models():
    if not HAS_API_KEY:
        return
    res = benchmark_endpoint('/api/models')
    # models listing might be slow; set a lenient threshold
    assert res['avg_ms'] < 5000


def test_perf_pipeline_progress():
    # start pipeline
    r = requests.post(BASE_URL + '/api/pipeline/start', json={
        'selected_model': DEFAULT_MODEL,
        'data_sources': {'mcp': True, 'web': True, 'guardrails': True},
        'foundation_files': []
    })
    assert r.status_code in (200, 401)  # if api_key missing, 401
    if r.status_code != 200:
        return
    # poll status until progress > 0 (simulation)
    for _ in range(5):
        sr = requests.get(BASE_URL + '/api/pipeline/status')
        data = sr.json()
        if (data.get('progress') or 0) > 0:
            break
        time.sleep(0.5)
    assert (data.get('progress') or 0) > 0
