# google_all_api_access

This project integrates Google Sheets → Google GenAI → Gmail using simple OOP modules.

Quick files:
- `modules/sheets_client.py` — `SheetsClient` wrapper for gspread.
- `modules/genai_client.py` — `GenAIClient` wrapper for Google GenAI.
- `modules/email_client.py` — `EmailClient` wrapper for Gmail send flow.
- `google_all_api_access.py` — Orchestrator: read sheet → generate todo → send email.
- `dry_run.py` — Safe dry-run that only reads the Google Sheet and prints rows.

Setup
1. Install dependencies:

```bash
pip install -r google_all_api_access/requirements.txt
```

2. Set environment variables:

```bash
export GEMINI_API_KEY="your_gemini_api_key"
export TARGET_EMAIL="recipient@example.com"  # optional
```

3. Ensure credential files exist under `google_all_api_access/service_acccount_credentials/`:
- `optical-realm-409316-2b81506e6afb.json` — service account for Sheets.
- `credentials_gmail.json` — OAuth client secrets for Gmail.

Dry-run (safe)

This reads the sheet and prints a sample of rows without calling GenAI or sending email:

```bash
python3 google_all_api_access/dry_run.py
```

Full run

This runs the full orchestrator (first-time Gmail run will open a browser for consent):

```bash
python3 google_all_api_access/google_all_api_access.py
```

Notes
- The Gmail OAuth flow will create `token_gmail.pickle` on first run.
- If you prefer to skip Drive scopes, edit `modules/sheets_client.py` and use `open_by_key`.
