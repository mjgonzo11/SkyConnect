# SkyConnect Miami prototype

Phase 1 provides the private FastAPI service, two local SQLite stores, and fictional Miami operations fixtures. Booking, ticketing, passenger records and seat inventory belong to the legacy systems. The Phase 1 databases contain no legacy records.

## Local startup

Use Python 3.11 or newer. From the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e '.[test]'
.\.venv\Scripts\python.exe -m skyconnect.data --seed
.\.venv\Scripts\python.exe -m uvicorn skyconnect.private_api.main:app --host 127.0.0.1 --port 8000
```

In a second PowerShell window, check both health routes:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/health/live
Invoke-RestMethod http://127.0.0.1:8000/api/v1/health/ready
```

Liveness should return `{"status":"ok"}` and readiness should return `{"status":"ready"}` after both stores initialize. Readiness returns HTTP 503 when either store is missing, unreadable, or at the wrong schema version. Use Ctrl+C to stop Uvicorn.

The data directory defaults to `var/` relative to the current directory. Set `SKYCONNECT_DATA_DIR` in the shell before initializing or starting the API to use another directory. Rerun `python -m skyconnect.data --seed` to fill missing fixture rows. Existing rows are preserved. Omit `--seed` to create empty stores. The historical store remains empty until export functionality is added.

## Run tests

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Tests use temporary databases. Timestamp fields use fixed-width UTC text by application convention. The current schema enforces references, valid status values, positive versions, interval ordering, and one active gate per flight and one active crew assignment per slot. Cross-row scheduling and gate conflicts will be enforced by later operations services within write transactions.
