# SkyConnect Miami prototype

SkyConnect provides three browser workspaces and an operations desktop client backed by a shared FastAPI API and fictional Miami data. Booking, ticketing, passenger records and seat inventory belong to the legacy systems.

## Student verification setup

Use Python 3.11 or newer with Tkinter. Open PowerShell in the repository root. On this workstation:

```powershell
Set-Location -LiteralPath 'C:\Users\mjgon\OneDrive\Documents\ChatGPT\Final project ECE 612'
if (-not (Test-Path .\.venv\Scripts\python.exe)) { python -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -e '.[test]'
.\.venv\Scripts\python.exe -m skyconnect.data --seed
.\.venv\Scripts\python.exe -c "import tkinter; print(tkinter.TkVersion)"
```

Create demo accounts once per data directory. The command prints three fictional usernames and their generated passwords. Keep that output for verification. The local credentials file contains salted hashes and is ignored by Git. Use the previously generated passwords if the accounts already exist.

```powershell
.\.venv\Scripts\python.exe -m skyconnect.private_api.demo_accounts
```

| Workspace | Demo username | Access |
| --- | --- | --- |
| Passenger | Public guest | No password. |
| Crew | `crew.demo` | Password printed by the demo account command. |
| Gate agent | `gate.demo` | Password printed by the demo account command. |
| Operations | `ops.demo` | Password printed by the demo account command. |

The data directory defaults to `var/` under the current directory. If you set `SKYCONNECT_DATA_DIR`, use the same value in setup and the private server terminal. To regenerate credentials without affecting an existing demo, choose a fresh data directory, initialize and seed it, then rerun account setup there. Generated credentials are for loopback classroom testing. The current HTTP sessions are held in memory by one backend process and expire after one hour or on restart.

## Launch all four clients

Run each block in a separate PowerShell window from the repository root. If either port is occupied, choose another port and update the URLs and `SKYCONNECT_PRIVATE_PORT` where applicable.

**Terminal 1 — private API and staff web pages**

```powershell
.\.venv\Scripts\python.exe -m uvicorn skyconnect.private_api.main:app --host 127.0.0.1 --port 8010
```

**Terminal 2 — passenger edge**

```powershell
$env:SKYCONNECT_PRIVATE_PORT = '8010'
.\.venv\Scripts\python.exe -m uvicorn skyconnect.web.public_edge:app --host 127.0.0.1 --port 8011
```

**Terminal 3 — browser and operations desktop**

```powershell
Start-Process 'http://127.0.0.1:8011/'
Start-Process 'http://127.0.0.1:8010/crew'
Start-Process 'http://127.0.0.1:8010/gate'
$env:SKYCONNECT_PRIVATE_PORT = '8010'
.\.venv\Scripts\python.exe -m skyconnect.desktop
```

Passenger uses the public-edge site. Open crew and gate in separate browser profiles, or sign out of one before signing into the other. Both staff pages share the backend session cookie. The desktop maintains its own session and opens a standalone Tk window.

If the Codex-bundled Python reports `Can't find a usable init.tcl`, and its base installation contains the Tcl/Tk scripts, copy those bundled scripts to the ignored workspace and retry the desktop in the same terminal:

```powershell
$phasePythonBase = .\.venv\Scripts\python.exe -c "import sys; print(sys.base_prefix)"
$phaseTcl = Join-Path (Get-Location) 'var\tcl'
New-Item -ItemType Directory -Force -Path $phaseTcl | Out-Null
Copy-Item -LiteralPath (Join-Path $phasePythonBase 'tcl\tcl8.6'), (Join-Path $phasePythonBase 'tcl\tk8.6') `
  -Destination $phaseTcl -Recurse -Force
$env:TCL_LIBRARY = Join-Path $phaseTcl 'tcl8.6'
$env:TK_LIBRARY = Join-Path $phaseTcl 'tk8.6'
.\.venv\Scripts\python.exe -m skyconnect.desktop
```

If the base installation lacks those folders, use a Windows Python installation that includes Tcl/Tk and create a virtual environment from that installation.

## Independently verify Phase 2

1. Passenger should show SC245 and SC371. The crew user should see only the SC245 duty assignment. The gate user should see D22 and D24. Inspect the browser Network panel for the corresponding JSON requests.
2. Sign into the desktop as operations. Verify two flights initially. Search for `ATL` and check that the summary changes to one of two. Clear search, click **Flight** twice and confirm sorting changes. Select **delayed** and check the empty result for the default schedule.
3. Try a wrong password and confirm the sign-in error. While signed into crew, open the gate page and verify the role error. Then sign into the gate account. Open [local API docs](http://127.0.0.1:8010/docs) to inspect the API.
4. In another PowerShell window, verify health, an anonymous protected request, an authorized crew request and a denied cross-role request:

```powershell
Invoke-RestMethod http://127.0.0.1:8010/api/v1/health/live
Invoke-RestMethod http://127.0.0.1:8010/api/v1/health/ready
try { Invoke-RestMethod http://127.0.0.1:8010/api/v1/ops/flights }
catch { [int]$_.Exception.Response.StatusCode } # 401

$phaseCrewPassword = Read-Host 'Crew demo password'
$phaseLogin = @{ username = 'crew.demo'; password = $phaseCrewPassword } | ConvertTo-Json
Invoke-RestMethod http://127.0.0.1:8010/api/v1/auth/login -Method Post `
  -ContentType 'application/json' -Body $phaseLogin -SessionVariable phaseCrewSession
Remove-Variable phaseCrewPassword, phaseLogin
Invoke-RestMethod http://127.0.0.1:8010/api/v1/crew/me/schedule -WebSession $phaseCrewSession
try { Invoke-RestMethod http://127.0.0.1:8010/api/v1/gate/flights -WebSession $phaseCrewSession }
catch { [int]$_.Exception.Response.StatusCode } # 403
Invoke-RestMethod http://127.0.0.1:8010/api/v1/auth/logout -Method Post -WebSession $phaseCrewSession
```

5. With the browser pages loaded and desktop signed in, stop Terminal 1 using Ctrl+C. Click **Refresh** on each web workspace and in the desktop. Expect an unavailable-service message. If the desktop already fetched rows, they remain visible in the window with a last-retrieved warning. Restart Terminal 1 and sign in again as needed. Close the desktop and use Ctrl+C to stop both Uvicorn processes when finished.

Readiness returns HTTP 503 when either store is missing, unreadable, or at the wrong schema version. Rerun the seed command to fill missing fixture rows. Existing rows are preserved. Omit `--seed` to initialize empty stores. The historical store remains empty until export functionality is added.

## Run tests

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Tests use temporary databases. Timestamp fields use fixed-width UTC text by application convention. The current schema enforces references, valid status values, positive versions, interval ordering, and one active gate per flight and one active crew assignment per slot. Cross-row scheduling and gate conflicts will be enforced by later operations services within write transactions.

## Independently verify Phase 3

Use a new ignored directory for a repeatable exercise. Use the same value in **each terminal** for the scenario. If the example directory already contains a completed run, choose a new suffix such as `phase3-study-02` in every terminal. To upgrade existing Phase 2 data instead, use its existing data directory and run `python -m skyconnect.data` while the app is stopped. Initialization applies operational schema v2 in place and retains historical schema v1. Existing rows and edits are preserved.

**Setup from the repository root**

```powershell
Set-Location -LiteralPath 'C:\Users\mjgon\OneDrive\Documents\ChatGPT\Final project ECE 612'
$env:SKYCONNECT_DATA_DIR = Join-Path (Get-Location) 'var\phase3-study-01'
$env:SKYCONNECT_PRIVATE_PORT = '8010'
$env:SKYCONNECT_REFRESH_SECONDS = '5'
.\.venv\Scripts\python.exe -m skyconnect.data --seed
.\.venv\Scripts\python.exe -m skyconnect.private_api.demo_accounts
.\.venv\Scripts\python.exe -m skyconnect.simulators.flight_feed setup
```

**Private API, public edge and clients**

Open separate PowerShell terminals in the repository root. Set the three environment variables above in each terminal. Start the private API and passenger edge in separate terminals, then open the browser and desktop clients from a third terminal:

```powershell
# Private API terminal
.\.venv\Scripts\python.exe -m uvicorn skyconnect.private_api.main:app --host 127.0.0.1 --port 8010

# Passenger edge terminal
.\.venv\Scripts\python.exe -m uvicorn skyconnect.web.public_edge:app --host 127.0.0.1 --port 8011

# Clients terminal
Start-Process 'http://127.0.0.1:8011/'
Start-Process 'http://127.0.0.1:8010/crew'
Start-Process 'http://127.0.0.1:8010/gate'
.\.venv\Scripts\python.exe -m skyconnect.desktop
```

Use separate browser profiles for crew and gate. Sign in with the locally generated demo credentials. If Tk reports a missing `init.tcl`, follow the Tcl/Tk workaround above. Run the verification steps below:

1. In Operations sign in as `ops.demo`, select **SC245**, and click **Update selected flight**. Choose `delayed`, enter `2026-12-10T15:30:00Z` (10:30 a.m. EST) and a fictional reason such as `Weather hold at Miami`. Submit and confirm the desktop displays version 2. Check that the passenger, crew and gate views change on the next successful poll. The crew view still shows only SC245. Compare each view's **Last retrieved** with the row's **Last confirmed update**.
2. In the setup terminal, call the independent simulator. It writes **SC371**, leaving the manual SC245 scenario intact. Expected results are valid HTTP 200, duplicate HTTP 200 with `duplicate: true`, stale HTTP 409, and invalid HTTP 422. The simulator uses a bearer key in an ignored local file and communicates only with the API.

```powershell
.\.venv\Scripts\python.exe -m skyconnect.simulators.flight_feed demo --expected-version 1
```

3. Inspect the operational database through a read-only connection. In a clean exercise these queries return two delayed flights at version 2, two audit rows with distinct sources, and two pending events. Running the seed command again preserves those edits.

```powershell
@'
from skyconnect.config import Settings
from skyconnect.data.database import connect

with connect(Settings.from_environment().operational_db, read_only=True) as db:
    for query in (
        "SELECT flight_number, status, version, estimated_departure_utc FROM flights ORDER BY flight_number",
        "SELECT flight_id, source, reason, confirmed_at_utc FROM flight_status_audit ORDER BY id",
        "SELECT flight_id, aggregate_version, event_type, status FROM outbox_events ORDER BY id",
    ):
        print([tuple(row) for row in db.execute(query)])
'@ | .\.venv\Scripts\python.exe -
```

4. Stop the private API with Ctrl+C while leaving the edge running. Allow one poll or click **Refresh**. Verify that previously retrieved rows are labeled when the server is unavailable. Restart the private API. Passenger recovers on the next successful poll. Sign in again to crew, gate and desktop because their sessions are held by the previous process. Check that both confirmed updates and pending events survived the restart.
5. Run `.\.venv\Scripts\python.exe -m pytest -v`. The suite exercises denial, payload validation, stale writes, duplicates, a forced outbox failure and database upgrade.

### Flight status command contract

- Operations uses `PATCH /api/v1/ops/flights/{flight_id}/status` with a signed-in Operations session. The simulator uses `POST /api/v1/integrations/flights/{flight_id}/status` with a bearer feed key. The public edge exposes neither command.
- Both accept a request UUID, expected flight version, status, reason and optional estimated departure. The feed also supplies its observation time. Timestamps must use ISO 8601 with an explicit offset. The server normalizes them to UTC. Operations reads include the immutable flight ID and its current version. Committed writes and exact replays return HTTP 200 with a `flight` receipt and a `duplicate` flag. Unknown flights return 404, stale or conflicting requests return 409, and invalid data returns 422.
- Prototype transitions are scheduled → delayed, cancelled or departed; delayed → scheduled, cancelled or departed; and departed → arrived. Arrived and cancelled are terminal. An existing delay may receive a revised estimate. Delay estimates must be later than scheduled departure. All other states clear the estimate, and every update requires a reason. These are fictional prototype rules.
- A receipt is scoped to the source, authenticated actor and UUID. Exact replay returns the original receipt even after later writes. A changed payload under the same UUID is rejected. The expected version prevents either source from overwriting changes it did not observe. Feed observations must also be later than the latest accepted observation for the flight and no later than the server clock. Manual writes use the server clock as their observation time.
- All workspaces use HTTP polling, with a default of 5 seconds. Set `SKYCONNECT_REFRESH_SECONDS` to a value between 1 and 300 for all client-hosting processes. A change appears on the next successful poll, subject to request latency and browser timer throttling. Manual refresh remains available. Pending outbox events are prepared for Phase 6 delivery and retries. Phase 3 sends no alerts.
