# Environment Setup for Verdant Aurelius

This guide explains how to securely configure environment variables—especially the OpenRouter API key—used by the UI server and pipeline.

## What is stored via environment variables
- OPENROUTER_API_KEY: Required to call the OpenRouter API.
- OPENROUTER_BASE_URL: Optional override (defaults to https://openrouter.ai/api/v1).
- DEFAULT_MODEL: Default model used when none is selected (e.g., kimi/k2).
- UVICORN_HOST and UVICORN_PORT: Optional development server settings.

## Quick start
1. Copy `.env.example` to `.env` and edit the values:
   ```sh
   cp .env.example .env
   # then edit .env and set OPENROUTER_API_KEY
   ```
2. Start the server:
   ```sh
   uvicorn ui.server:app --host 127.0.0.1 --port 8000 --reload
   ```

The server uses `python-dotenv` to load `.env` automatically. You can also export variables via your shell or macOS environment.

## Secure storage recommendations (macOS)
- Use Keychain or a password manager (e.g., 1Password) to store the API key long term.
- For per-session usage:
  ```sh
  export OPENROUTER_API_KEY="<your-key>"
  ```
- For system-wide environment:
  ```sh
  launchctl setenv OPENROUTER_API_KEY "<your-key>"
  ```

## Do NOT commit secrets
- Keep `.env` untracked or use environment managers.
- The repository includes `.env.example` only.

## Validation and error handling in the app
- The server returns 401 for `/api/models`, `/api/chat`, `/api/compare`, and `/api/pipeline/start` if `OPENROUTER_API_KEY` is missing.
- UI shows status in the header and alerts when actions cannot proceed due to missing/invalid credentials.

## Optional: set default model
Set `DEFAULT_MODEL` in your environment or `.env` to choose a default model used by the server and UI when none is selected. Example:

```
DEFAULT_MODEL=kimi/k2
```

## Troubleshooting
- If models fail to load: Ensure `OPENROUTER_API_KEY` is set and valid.
- If UI shows "Server: error": Check server logs and confirm the FastAPI server is running.
- To refresh models list, click "Refresh" in the sidebar.
","}  explanation: 