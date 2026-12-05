# SkyConnect Miami prototype

SkyConnect provides three browser workspaces and an operations desktop client backed by a shared FastAPI API and fictional Miami data. Booking, ticketing, passenger records and seat inventory belong to the legacy systems.

For a current full-system rehearsal, use the [final demonstration runbook](#current-final-demonstration-runbook). Earlier phase procedures are preserved for historical verification.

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

Readiness returns HTTP 503 when either store is missing, unreadable, or at the wrong schema version. Rerun the seed command to fill missing fixture rows. Existing rows are preserved. Omit `--seed` to initialize empty stores. In a fresh study, historical reporting remains empty until published events are exported.

## Run tests

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Tests use temporary databases. Timestamp fields use fixed-width UTC text by application convention. The current schema enforces references, valid status values, positive versions, interval ordering, and one active gate per flight and one active crew assignment per slot. Crew scheduling checks cross-row eligibility within write transactions. Gate reassignment is outside the implemented workflow.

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
- A receipt is scoped to the source, authenticated actor and UUID. Exact replay returns the original receipt even after later writes. A changed payload under the same UUID is rejected. The expected version prevents either source from overwriting changes it did not observe. Feed observations must also be later than the stored observation and no later than the server clock. Manual writes use the server clock without letting the stored observation move backwards. Same-clock manual updates are ordered by version.
- All workspaces use HTTP polling, with a default of 5 seconds. Set `SKYCONNECT_REFRESH_SECONDS` to a value between 1 and 300 for all client-hosting processes. A change appears on the next successful poll, subject to request latency and browser timer throttling. Manual refresh remains available. Pending outbox events are prepared for Phase 6 delivery and retries. Phase 3 sends no alerts.

## Independently verify Phase 4 crew scheduling

Use a fresh ignored study directory for each run. In **each PowerShell terminal**, from the repository root, set:

```powershell
Set-Location -LiteralPath 'C:\Users\mjgon\OneDrive\Documents\ChatGPT\Final project ECE 612'
$env:SKYCONNECT_DATA_DIR = Join-Path (Get-Location) 'var\phase4-study-01'
$env:SKYCONNECT_PRIVATE_PORT = '8010'
$env:SKYCONNECT_REFRESH_SECONDS = '5'
$env:SKYCONNECT_MINIMUM_REST_HOURS = '10'
$env:SKYCONNECT_MAXIMUM_DUTY_HOURS = '12'
```

Run once in the setup terminal. Save the fictional passwords printed by account setup. The optional fixture command creates new fictional records without overwriting existing rows. For an existing Phase 3 database, select its data directory and run only `python -m skyconnect.data` with the server stopped to upgrade operational v2 to v3. Historical stays v1.

```powershell
.\.venv\Scripts\python.exe -m skyconnect.data.crew_demo
.\.venv\Scripts\python.exe -m skyconnect.private_api.demo_accounts
```

Launch each server in its own terminal. Use a third terminal for the browsers and desktop. Apply the common settings above before each block. If Tk fails to load `init.tcl`, use the Tcl/Tk workaround in the Phase 2 instructions.

```powershell
# Private API terminal
.\.venv\Scripts\python.exe -m uvicorn skyconnect.private_api.main:app --host 127.0.0.1 --port 8010

# Passenger edge terminal
.\.venv\Scripts\python.exe -m uvicorn skyconnect.web.public_edge:app --host 127.0.0.1 --port 8011

# Client terminal
Start-Process 'http://127.0.0.1:8010/crew'
Start-Process 'http://127.0.0.1:8011/'
.\.venv\Scripts\python.exe -m skyconnect.desktop
```

### Repeatable staffing and issue scenario

1. Sign into Crew as `crew.demo`. SC245 belongs to Demo Captain Rowan, with availability shown and a rest warning. The fictional prior duty ends at 08:00 UTC and the current assignment starts at 13:30 UTC, a 5.5-hour gap. Report a concern against SC245, for example `Conflicting report time`.
2. Sign into the desktop as `ops.demo` and open **Crew scheduling**. Choose SC245. In **Scheduling issues**, select the crew concern and click **Resolve**, entering a reason. The Crew page shows its resolved state after polling. **Acknowledge** is also available for open issues.
3. Click **Auto schedule** on SC245. It fills the first officer and cabin slots and keeps Rowan's captain assignment. Expect **fully staffed, 3/3**, with a separate rest warning and an open rest issue. Staffing counts confirmed slots. Policy warnings remain visible even when every slot is filled.
4. Select SC371 and click **Auto schedule**. In this sequence, expect **partially staffed, 1/4**. Demo Captain Cedar (`demo-c11`) is selected before equally ranked Vale. SC245 already uses the base first officer and cabin crew, creating overlap. View SC371's first officer candidates for Ash's missing qualification, Birch's insufficient availability and Oak's excessive continuous duty. The special cabin slot needs `DEMO-SPECIAL` and has no eligible candidate. Expect three shortage issues. A rerun with no changes keeps those unresolved issues without duplication.
5. Return to SC245, select the captain slot, choose Demo Captain Vale (`demo-c12`), and click **Assign selected candidate**. Enter a reason. The server confirms the replacement, preserving Rowan's old assignment as inactive. The Crew page shows no current assignments for Rowan on its next poll. Reported issues remain available to their original owner for follow-up.
6. Stop the private API while leaving the edge running. A refresh shows an outage notice and retained data. Scheduling writes require a server response. Restart the private API against the same study directory, sign in again, and inspect both crew boards and the issue history. Persisted assignment, audit and outbox state remains available.

### Authorization, persistence and tests

From a separate terminal with the same settings, verify anonymous and Crew access boundaries. The two protected Operations calls below should return 401 and 403 respectively. The public edge must return 404 for the staffing route.

```powershell
$phaseBoard = 'http://127.0.0.1:8010/api/v1/ops/flights/demo-245/crew'
try { Invoke-RestMethod $phaseBoard } catch { [int]$_.Exception.Response.StatusCode }
$phasePassword = Read-Host 'Crew demo password'
$phaseLogin = @{ username = 'crew.demo'; password = $phasePassword } | ConvertTo-Json
Invoke-RestMethod 'http://127.0.0.1:8010/api/v1/auth/login' -Method Post -ContentType 'application/json' -Body $phaseLogin -SessionVariable phaseCrew
Remove-Variable phasePassword, phaseLogin
try { Invoke-RestMethod $phaseBoard -WebSession $phaseCrew } catch { [int]$_.Exception.Response.StatusCode }
try { Invoke-RestMethod 'http://127.0.0.1:8011/api/v1/ops/flights/demo-245/crew' } catch { [int]$_.Exception.Response.StatusCode }
```

Inspect durable state read-only before and after restart. In the exact fixture sequence above, expect SC245 captain Vale with Rowan inactive, SC371 captain Cedar, a resolved crew concern, one rest issue, three shortages and corresponding pending crew events.

```powershell
@'
from skyconnect.config import Settings
from skyconnect.data.database import connect

settings = Settings.from_environment()
for store in (settings.operational_db, settings.historical_db):
    with connect(store, read_only=True) as db:
        print(store.name, db.execute("PRAGMA user_version").fetchone()[0])
        print(tuple(db.execute("PRAGMA integrity_check").fetchone()))
        print("foreign key violations", db.execute("PRAGMA foreign_key_check").fetchall())
with connect(settings.operational_db, read_only=True) as db:
    for sql in (
        "SELECT slot_id, crew_id, active FROM crew_assignments ORDER BY slot_id, active",
        "SELECT flight_id, kind, state FROM crew_scheduling_issues ORDER BY opened_at_utc",
        "SELECT flight_id, action FROM crew_scheduling_audit ORDER BY id",
        "SELECT flight_id, event_type, status FROM crew_outbox_events ORDER BY id",
    ):
        print([tuple(row) for row in db.execute(sql)])
'@ | .\.venv\Scripts\python.exe -
.\.venv\Scripts\python.exe -m pytest -v
```

### Private scheduling API

- `GET /api/v1/ops/flights/{flight_id}/crew` returns staffing, slots, eligibility, availability and issues for Operations. `POST` to the same prefix plus `/schedule`, `/assignments`, or `/issues/review` starts a run, assigns or replaces crew, or reviews an issue. Mutations accept a request UUID and expected scheduling revision. Assignment adds slot ID, crew ID and reason. Issue review adds issue ID, target state and reason.
- `GET /api/v1/crew/me/schedule` includes self-scoped availability, warnings and issues. `POST /api/v1/crew/me/flights/{flight_id}/issues` accepts a request UUID, slot ID and reason. It derives crew identity from the server session.
- Automatic scheduling can confirm a partial result. A no-change repeat can return the same staffing state without adding issues. Manual rejection returns 409 with a replayable receipt and no assignment changes. Exact request retries are safe. A changed payload under the same request ID, a stale revision or a closed flight returns 409. The backend rejects missing role authorization and the public edge forwards no scheduling paths.
- Half-open UTC intervals make exact adjacency continuous duty. Any positive gap needs at least the configured rest. The preceding seven days of merged duty and assignment intervals determine workload. Candidate selection is greedy by workload and stable crew ID. The eligible flight statuses are scheduled and delayed. Defaults are 10 hours minimum rest and 12 hours maximum continuous duty, solely for the fictional prototype.

## Independently verify Phase 5 Gate and legacy integration

Run from the repository root. Apply the same environment in each PowerShell terminal. Choose a new study suffix if repeating the exercise. The operational and historical study databases are separate from the legacy database and from the earlier phase verification databases.

```powershell
Set-Location -LiteralPath 'C:\Users\mjgon\OneDrive\Documents\ChatGPT\Final project ECE 612'
$env:SKYCONNECT_DATA_DIR = Join-Path (Get-Location) 'var\phase5-study-01\skyconnect'
$env:SKYCONNECT_LEGACY_DB = Join-Path (Get-Location) 'var\phase5-study-01\legacy\reservations.sqlite3'
$env:SKYCONNECT_LEGACY_KEY_FILE = Join-Path $env:SKYCONNECT_DATA_DIR 'legacy.key'
$env:SKYCONNECT_PRIVATE_PORT = '8010'
$env:SKYCONNECT_LEGACY_PORT = '8012'
$env:SKYCONNECT_LEGACY_TIMEOUT_SECONDS = '2'
$env:SKYCONNECT_MINIMUM_CONNECTION_MINUTES = '45'
```

Initialize in the setup terminal. Note the fictional `gate.demo` password printed by account setup. The key command writes an ignored local file and does not print the key. Legacy `init` initializes an empty store. `seed` initializes and populates the fictional records.

```powershell
.\.venv\Scripts\python.exe -m skyconnect.data --seed
.\.venv\Scripts\python.exe -m skyconnect.private_api.demo_accounts
.\.venv\Scripts\python.exe -m skyconnect.legacy seed
.\.venv\Scripts\python.exe -m skyconnect.legacy key
```

Start each command in its own terminal after applying the common environment:

```powershell
# Terminal 1 — legacy reservation service
.\.venv\Scripts\python.exe -m uvicorn skyconnect.legacy.main:app --host 127.0.0.1 --port 8012

# Terminal 2 — SkyConnect private API
.\.venv\Scripts\python.exe -m uvicorn skyconnect.private_api.main:app --host 127.0.0.1 --port 8010

# Terminal 3 — public passenger edge
.\.venv\Scripts\python.exe -m uvicorn skyconnect.web.public_edge:app --host 127.0.0.1 --port 8011
```

From the setup terminal:

```powershell
Invoke-RestMethod 'http://127.0.0.1:8012/api/v1/health/ready'
Invoke-RestMethod 'http://127.0.0.1:8010/api/v1/health/ready'
Start-Process 'http://127.0.0.1:8010/gate'
Start-Process 'http://127.0.0.1:8011/'
```

Sign into Gate. **Operations** should show SC245 at D22 with 1/3 crew slots staffed and SC371 at D24 with 0/3. **Seat Availability** should show SC245 at **180 capacity, 144 reserved, 36 available**, including six available Business and 30 Economy seats. SC371 is sold out at **160 capacity, 160 reserved, zero available**. Reserved means consumed fixture inventory and does not indicate onboard occupancy.

In **Connecting Flights**, use these fictional bookings. These expectations assume the Phase 5 seed and default 45-minute policy.

| Reference | Expected result |
| --- | --- |
| `MIA001` | SC245 → SC501 at ATL, 45 minutes, appears sufficient |
| `TIGHT1` | SC245 → SC502 at ATL, 25 minutes, requires review |
| `MISSED` | SC245 → SC503 at ATL, onward departure precedes arrival by 25 minutes, potentially missed |
| `NODATA` | SC245 → SC504 at ATL, missing onward departure, cannot assess |
| `MIA002` | SC371 alone, no connecting flights |
| `MIAGT1` | SC604 → SC371 at MIA, 110 minutes, onward SkyConnect status and gate D24 |
| `ABSENT` or `AWAY01` | Booking not found. The latter exists outside Miami scope. |

Change the selected flight or booking text and verify that the previous lookup disappears. Log out and confirm the booking clears. If you delay SC245 through the existing Operations command with a departure estimate but no arrival estimate, the SC245 inbound connection becomes **cannot assess**. The connection policy uses arrival and onward departure. It uses authoritative estimates where recorded and planned times where applicable, treats cancellation as potentially missed, and labels legacy-only segments as schedule data with unknown current status. It does not infer an arrival estimate or guarantee a connection.

Stop Terminal 1 and check that **Operations** still works and the two legacy lookups show unavailable messages. Restart Terminal 1 and repeat both lookups. Stop Terminal 2 and verify legacy is independent with a direct authenticated inventory request. Do not paste the key into notes or browser tools:

```powershell
$phaseLegacyKey = (Get-Content -Raw -LiteralPath $env:SKYCONNECT_LEGACY_KEY_FILE).Trim()
Invoke-RestMethod 'http://127.0.0.1:8012/api/v1/inventory/demo-245' -Headers @{ Authorization = "Bearer $phaseLegacyKey" }
Remove-Variable phaseLegacyKey
try { Invoke-RestMethod 'http://127.0.0.1:8012/api/v1/inventory/demo-245' } catch { [int]$_.Exception.Response.StatusCode } # 401
try { Invoke-RestMethod 'http://127.0.0.1:8011/api/v1/gate/operations' } catch { [int]$_.Exception.Response.StatusCode } # 404
.\.venv\Scripts\python.exe -m pytest -v
```

After restarting the private API, an anonymous request to its Gate endpoints should return 401 and the Crew and Operations roles should receive 403. Gate uses its own role and no-store responses. The browser sends booking references in POST bodies to the private API, keeps results in temporary page state and never receives the legacy credential.

### Phase 5 HTTP contracts and storage

| Service | Method and path | Contract |
| --- | --- | --- |
| Legacy | `GET /api/v1/health/live`, `GET /api/v1/health/ready` | Process liveness and readiness for the legacy database and key |
| Legacy | `GET /api/v1/inventory/{flight_id}` | Bearer-authenticated cabin capacity and reserved counts, keyed by immutable cross-system ID |
| Legacy | `POST /api/v1/itineraries/lookup` | Bearer-authenticated, read-only lookup by six-character reference in JSON. Returns ordered Miami-scoped segments. |
| Private | `GET /api/v1/gate/operations` and `GET /api/v1/gate/flights/{flight_id}/inventory` | Gate role. Operational projection or typed legacy inventory and retrieval time. |
| Private | `POST /api/v1/gate/itinerary` | Gate role. Read-only itinerary overlay and connection assessment. |

Legacy owns its schema v1 with passengers, bookings, flight inventory, cabin inventory and ordered itinerary segments. SkyConnect's operational v3 and historical v1 schemas remain unchanged. The private adapter uses a fixed loopback host, configured port, bounded socket timeout, response-size cap and no retries. This is a loopback simulation with shared-key authentication. Existing databases, outboxes, and event delivery semantics are unchanged. Inventory mutations, upgrade and voucher workflows, rebooking, refunds, ticketing and payments remain outside Phase 5.

## Independently verify Phase 6 events and notifications

The steps below describe expected outcomes. Record your actual results separately. Use PowerShell from the repository root. Keep credentials and sample database copies under ignored local paths.

### 1. Review the checkpoint and migrate a disposable copy

```powershell
Set-Location -LiteralPath 'C:\Users\mjgon\OneDrive\Documents\ChatGPT\Final project ECE 612'
git status --short --branch
git log -3 --oneline
git diff --stat 35a3f029218ef9a99445268777f519a0641b7cd0 HEAD
git diff --check 35a3f029218ef9a99445268777f519a0641b7cd0 HEAD
.\.venv\Scripts\python.exe -m pytest -v
```

Stop processes using the Phase 5 study data before the copy, or select another existing v3 source. Choose a new suffix if the backup or migration copy names already exist. This script inspects the original read-only, creates a SQLite backup and then upgrades a separate working copy. It does not reseed or modify the source.

```powershell
$env:SKYCONNECT_V3_SOURCE = Join-Path (Get-Location) 'var\phase5-study-01\skyconnect'
$env:SKYCONNECT_V3_BACKUP = Join-Path (Get-Location) 'var\phase6-v3-backup-01'
$env:SKYCONNECT_V4_COPY = Join-Path (Get-Location) 'var\phase6-v4-migration-01'
@'
import os
from pathlib import Path
from skyconnect.config import Settings
from skyconnect.data.database import connect, initialize

source, backup, working = (Path(os.environ[name]) for name in (
    "SKYCONNECT_V3_SOURCE", "SKYCONNECT_V3_BACKUP", "SKYCONNECT_V4_COPY"))
old = Settings(source)
with connect(old.operational_db, read_only=True) as db:
    assert db.execute("PRAGMA user_version").fetchone()[0] == 3
backup.mkdir(parents=True)
working.mkdir(parents=True)
for name in ("operational.sqlite3", "historical.sqlite3"):
    with connect(source / name, read_only=True) as original, connect(backup / name) as saved:
        original.backup(saved)
    with connect(backup / name, read_only=True) as saved, connect(working / name) as destination:
        saved.backup(destination)

def inspect(path):
    with connect(path, read_only=True) as db:
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        return db.execute("PRAGMA user_version").fetchone()[0]

def snapshot(path):
    tables = ("flights", "crew_assignments", "flight_status_audit", "crew_scheduling_audit",
              "crew_scheduling_receipts", "outbox_events", "crew_outbox_events")
    with connect(path, read_only=True) as db:
        return {table: [tuple(row) for row in db.execute(f"SELECT * FROM {table} ORDER BY rowid")]
                for table in tables}

upgraded = Settings(working)
assert inspect(backup / "operational.sqlite3") == 3
before = snapshot(upgraded.operational_db)
initialize(upgraded, operational_version=4, historical_version=1)
initialize(upgraded, operational_version=4, historical_version=1)
assert snapshot(upgraded.operational_db) == before
assert inspect(upgraded.operational_db) == 4
assert inspect(upgraded.historical_db) == 1
print("Selected rows preserved:", {table: len(rows) for table, rows in before.items()})
print("Operational copy upgraded from 3 to 4; historical remains 1.")
'@ | .\.venv\Scripts\python.exe -
```

### 2. Set up and start the isolated demonstration

In **every** PowerShell terminal, set:

```powershell
Set-Location -LiteralPath 'C:\Users\mjgon\OneDrive\Documents\ChatGPT\Final project ECE 612'
$env:SKYCONNECT_DATA_DIR = Join-Path (Get-Location) 'var\phase6-study-01\skyconnect'
$env:SKYCONNECT_LEGACY_DB = Join-Path (Get-Location) 'var\phase6-study-01\legacy\reservations.sqlite3'
$env:SKYCONNECT_LEGACY_KEY_FILE = Join-Path $env:SKYCONNECT_DATA_DIR 'legacy.key'
$env:SKYCONNECT_PRIVATE_PORT = '8010'
$env:SKYCONNECT_LEGACY_PORT = '8012'
$env:SKYCONNECT_REFRESH_SECONDS = '5'
$env:SKYCONNECT_MINIMUM_REST_HOURS = '10'
$env:SKYCONNECT_MAXIMUM_DUTY_HOURS = '12'
```

In the setup terminal, use the masked prompts to enter and remember fictional passwords for the three demo roles:

```powershell
.\.venv\Scripts\python.exe -m skyconnect.data.crew_demo
.\.venv\Scripts\python.exe -m skyconnect.private_api.demo_accounts --prompt
.\.venv\Scripts\python.exe -m skyconnect.legacy seed
.\.venv\Scripts\python.exe -m skyconnect.legacy key
```

Start each service in a separate terminal with the same environment. The dispatcher has no HTTP port.

```powershell
# Private API terminal
.\.venv\Scripts\python.exe -m uvicorn skyconnect.private_api.main:app --host 127.0.0.1 --port 8010

# Public edge terminal
.\.venv\Scripts\python.exe -m uvicorn skyconnect.web.public_edge:app --host 127.0.0.1 --port 8011

# Legacy terminal
.\.venv\Scripts\python.exe -m uvicorn skyconnect.legacy.main:app --host 127.0.0.1 --port 8012

# Dispatcher terminal
.\.venv\Scripts\python.exe -m skyconnect.events run

# Client terminal
Start-Process 'http://127.0.0.1:8011/'
Start-Process 'http://127.0.0.1:8010/crew'
Start-Process 'http://127.0.0.1:8010/gate'
.\.venv\Scripts\python.exe -m skyconnect.desktop
```

Use separate browser profiles for Crew and Gate, and the [Tcl/Tk workaround above](#launch-all-four-clients) if Tk cannot load `init.tcl`. Sign in with the masked setup passwords. Open the notification panel in each browser and the desktop **Notifications** window.

### 3. Verify committed events, read state, and dispatcher recovery

1. In Operations, delay SC245 to `2026-12-10T15:30:00Z` with a fictional reason. Expect the flight change to confirm before asynchronous processing is required. On the next successful feed poll, Passenger, Gate, Operations and Rowan's Crew view show an SC245 delay notification. The time of the event and the time of retrieval are separate.
2. Mark the Crew alert read, then reload or sign in again. The read flag persists for that username. Verify Operations or Gate still has its own unread indicator. The automated isolation test also covers two users sharing one role.
3. Stop **only** the dispatcher with Ctrl+C. Delay unstaffed SC371 to `2026-12-10T16:20:00Z`. The flight board changes and the outbox row commits. The notification feeds retain the existing SC245 alert and have no SC371 alert yet.
4. Restart the dispatcher with `python -m skyconnect.events run` using the same study directory. Expect SC371 alerts for Passenger, Gate and Operations. Rowan receives none because SC371 had no active crew at commit. Leave all databases intact.
5. Before replacing Rowan, submit a concern in Crew and acknowledge and resolve it in the SC245 Operations crew window. Auto-schedule SC245. Expect notifications for the confirmed assignments and Rowan's existing rest warning. Auto-schedule SC371 after SC245 and inspect staffing shortages. Passenger and Gate receive none of the crew events. Reassign the SC245 captain slot to `demo-c12` when eligible. Rowan receives a removal notification. The read-only query below can verify separate receipts for both crew IDs.
6. To check ordering, stop the dispatcher again and make two consecutive permitted SC245 edits, such as delayed → scheduled → delayed. Restart it. Compare published stream positions and notification text with the current flight board. Both alerts describe committed changes. The board continues to show the current state.
7. Stop the continuous dispatcher. Once the work is drained, run `once` twice. The second run should report zero publications and delivery attempts. Read-only counts should be unchanged. Restart the continuous dispatcher only if more events remain to be generated.

```powershell
.\.venv\Scripts\python.exe -m skyconnect.events once
.\.venv\Scripts\python.exe -m skyconnect.events once
Invoke-RestMethod 'http://127.0.0.1:8011/api/v1/public/notifications?limit=5'
try { Invoke-RestMethod 'http://127.0.0.1:8011/api/v1/crew/notifications' } catch { [int]$_.Exception.Response.StatusCode } # 404
try { Invoke-RestMethod 'http://127.0.0.1:8010/api/v1/crew/notifications' } catch { [int]$_.Exception.Response.StatusCode } # 401
```

### 4. Inspect delivery state and reproduce failures safely

The test selection uses temporary data, an injected SQLite failure and a deterministic clock. It verifies pending recovery, partial-effect rollback, backoff, per-stream blocking, dead letters, replay and duplicate prevention. It creates no failure route and does not edit the study database.

```powershell
.\.venv\Scripts\python.exe -m pytest -v tests/test_event_bus.py -k 'retry_order or interrupted_delivery or invalid_outbox'
.\.venv\Scripts\python.exe -m skyconnect.events failed
@'
from skyconnect.config import Settings
from skyconnect.data.database import connect

with connect(Settings.from_environment().operational_db, read_only=True) as db:
    for query in (
        "SELECT id,flight_id,aggregate_version,status FROM outbox_events ORDER BY id",
        "SELECT id,producer,producer_id,flight_id,stream_position,event_type FROM bus_events ORDER BY producer,flight_id,stream_position",
        "SELECT event_id,consumer,state,attempts,replay_count FROM event_deliveries ORDER BY event_id",
        "SELECT event_id,audience,recipient,category FROM notifications ORDER BY event_id,audience,recipient",
        "SELECT notification_id,username,read_at_utc FROM notification_reads ORDER BY notification_id,username",
    ):
        print([tuple(row) for row in db.execute(query)])
'@ | .\.venv\Scripts\python.exe -
Get-Content skyconnect/data/sql/operational_v4.sql, skyconnect/events/bus.py, skyconnect/events/projections.py, skyconnect/private_api/notifications.py
```

The `failed` command lists at most 100 retry or dead records. A transient dead letter can be queued explicitly with `python -m skyconnect.events replay 'flight:1'`, substituting the event ID shown by `failed`. This retains its ID and lifetime attempts and starts another bounded cycle. Permanent invalid events cannot be replayed. Leave the regular demonstration unmodified and use the isolated test for deterministic failures.

### 5. Record the independent checkpoint

Capture your actual test totals, notification recipients, ordering, data preservation and outage results. Note any unverified area separately. Do not include passwords, service keys, or session cookies. Submit the observations as a distinct student verification prompt before approving Phase 7.

### Dispatcher and API reference

- `run`, `once`, `failed`, and `replay` are local commands. Defaults are a 1 s poll, batch size 25, 5 attempts per retry cycle, 1 s initial backoff and 30 s maximum backoff. Use `--poll`, `--batch`, `--attempts`, `--initial-delay`, and `--max-delay` or the corresponding `SKYCONNECT_EVENTS_POLL`, `SKYCONNECT_EVENTS_BATCH`, `SKYCONNECT_EVENTS_ATTEMPTS`, `SKYCONNECT_EVENTS_INITIAL_DELAY`, and `SKYCONNECT_EVENTS_MAX_DELAY` variables. Each step publishes up to one batch per producer and attempts up to one delivery batch.
- Public `GET /api/v1/public/notifications` is the only notification route on the edge. Private `GET /api/v1/{crew|gate|ops}/notifications` derives role and recipient from the session. `POST /api/v1/{crew|gate|ops}/notifications/{id}/read` is idempotent. Private responses are no-store. Feeds default to 25 items and allow 1–100, ordered by occurrence time then stable notification ID. Unread counts shown by clients are for the retrieved page.
- Producer outbox rows stay pending by their original schema. `bus_events` records publication with `flight:<id>` and `crew:<id>`; `event_deliveries` records consumer state. Retries hold later known events in the same producer/flight stream until completion or dead-lettering. Other streams continue. Replayed older incidents may appear later in delivery. Notifications are historical and never write flight or crew state.

## Independently verify Phase 7 historical analytics

### 1. Review and back up the verified Phase 6 study

Work from the repository root. Stop processes using the source study before copying both stores so the backup pair describes a stable study. Use a new suffix for each verification run.

```powershell
Set-Location -LiteralPath 'C:\Users\mjgon\OneDrive\Documents\ChatGPT\Final project ECE 612'
git status --short --branch
git log -3 --oneline
git diff --check 413d769d9fd673462fba689f0491094a82fb1b988f HEAD
```

Copy the verified operational v4 and historical v1 stores with the SQLite backup API, then migrate the copy. The student study stays in its original directory. The legacy database does not participate in historical export or migration.

```powershell
$env:SKYCONNECT_V4_SOURCE = Join-Path (Get-Location) 'var\phase6-study-01\skyconnect'
$env:SKYCONNECT_DATA_DIR = Join-Path (Get-Location) 'var\phase7-v4-copy-01'
@'
import os
from pathlib import Path
from skyconnect.config import Settings
from skyconnect.data.database import connect, initialize

source = Path(os.environ["SKYCONNECT_V4_SOURCE"])
target = Settings.from_environment()
for name, version in (("operational.sqlite3", 4), ("historical.sqlite3", 1)):
    with connect(source / name, read_only=True) as original:
        assert original.execute("PRAGMA user_version").fetchone()[0] == version
target.data_dir.mkdir(parents=True)
for name in ("operational.sqlite3", "historical.sqlite3"):
    with connect(source / name, read_only=True) as original, connect(target.data_dir / name) as copy:
        original.backup(copy)
def snapshot(path, tables):
    with connect(path, read_only=True) as db:
        return {name: [tuple(row) for row in db.execute(f"SELECT * FROM {name} ORDER BY rowid")]
                for name in tables}
tables = ("flights", "crew_assignments", "outbox_events", "crew_outbox_events",
          "bus_events", "event_deliveries", "notifications", "notification_reads",
          "flight_status_audit", "crew_scheduling_audit", "crew_scheduling_receipts")
before = snapshot(target.operational_db, tables)
initialize(target)
initialize(target)
assert snapshot(target.operational_db, tables) == before
for store, version in ((target.operational_db, 5), (target.historical_db, 2)):
    with connect(store, read_only=True) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == version
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
with connect(target.operational_db, read_only=True) as db:
    assert db.execute("SELECT count(*) FROM event_export_sequence").fetchone()[0] == len(before["bus_events"])
print("Operational v5, historical v2. Selected source rows preserved.")
'@ | .\.venv\Scripts\python.exe -
.\.venv\Scripts\python.exe -m skyconnect.reporting export
.\.venv\Scripts\python.exe -m skyconnect.reporting export
.\.venv\Scripts\python.exe -m skyconnect.reporting status
```

On the verified 16-event Phase 6 study copy, the reference expectation is 16 accepted facts, zero rejections and no added facts on the second export. Across the full Miami occurrence-date range, the metric expectations in table order below are **4, 3, 2, 0, 3, 1, 3, 1, 1, 2**. Those are verification targets, and the application calculates them from the actual facts. If the copy contains additional events or invalid data, inspect the counts before drawing conclusions.

```powershell
@'
from datetime import date
from skyconnect.config import Settings
from skyconnect.data.database import connect
from skyconnect.reporting.reports import report

settings = Settings.from_environment()
with connect(settings.historical_db, read_only=True) as db:
    first, last = db.execute("SELECT min(event_local_date), max(event_local_date) FROM historical_events").fetchone()
if first:
    print(report(settings, date.fromisoformat(first), date.fromisoformat(last), include_daily=False))
else:
    print("No sequenced historical facts.")
'@ | .\.venv\Scripts\python.exe -
```

### 2. Start an isolated live study and reporting worker

Set the same environment in each PowerShell terminal:

```powershell
Set-Location -LiteralPath 'C:\Users\mjgon\OneDrive\Documents\ChatGPT\Final project ECE 612'
$env:SKYCONNECT_DATA_DIR = Join-Path (Get-Location) 'var\phase7-study-01\skyconnect'
$env:SKYCONNECT_LEGACY_DB = Join-Path (Get-Location) 'var\phase7-study-01\legacy\reservations.sqlite3'
$env:SKYCONNECT_LEGACY_KEY_FILE = Join-Path $env:SKYCONNECT_DATA_DIR 'legacy.key'
$env:SKYCONNECT_PRIVATE_PORT = '8010'
$env:SKYCONNECT_LEGACY_PORT = '8012'
```

In the setup terminal, create fictional data and enter masked demo passwords. If the interactive setup fails in PowerShell, use the existing demo account generation command in your own terminal and keep its output private.

```powershell
.\.venv\Scripts\python.exe -m skyconnect.data.crew_demo
.\.venv\Scripts\python.exe -m skyconnect.private_api.demo_accounts --prompt
.\.venv\Scripts\python.exe -m skyconnect.legacy seed
.\.venv\Scripts\python.exe -m skyconnect.legacy key
```

Use separate terminals for these commands. Leave the nightly worker off until step 3 if you want to use it to catch up.

```powershell
# Private
.\.venv\Scripts\python.exe -m uvicorn skyconnect.private_api.main:app --host 127.0.0.1 --port 8010
# Passenger edge
.\.venv\Scripts\python.exe -m uvicorn skyconnect.web.public_edge:app --host 127.0.0.1 --port 8011
# Legacy
.\.venv\Scripts\python.exe -m uvicorn skyconnect.legacy.main:app --host 127.0.0.1 --port 8012
# Dispatcher
.\.venv\Scripts\python.exe -m skyconnect.events run
# Optional continuous nightly worker
.\.venv\Scripts\python.exe -m skyconnect.reporting run
# Client
.\.venv\Scripts\python.exe -m skyconnect.desktop
```

See the earlier Tcl/Tk workaround if the desktop reports missing `init.tcl`.

### 3. Demonstrate export, reporting, CSV and recovery

1. Sign into Operations. Delay SC245 to `2026-12-10T15:30:00Z` with a fictional reason, then auto-schedule SC245 in **Crew scheduling**. Wait for the dispatcher to publish. The new store should show awaiting export until the first ETL run.
2. In the setup terminal run `export` twice, and open **Analytics** in the desktop. Select the Miami date on which you ran the events. Expect four facts from one delay, two assignments and one rest warning. The second run adds zero facts. **Save displayed CSV** uses the displayed snapshot and date range. Select your own local destination, such as Downloads. It writes UTF-8 with BOM and the same daily columns as the API.
3. Leave the ETL worker stopped. Delay SC371 to `2026-12-10T16:20:00Z` and wait for its notification. The historical metrics stay unchanged, with one event awaiting export. Run the nightly check once, then repeat. With a fresh study and no prior successful nightly check, the first catches up and the second reports `already_exported`. Refresh Analytics and expect two distinct delayed flights.
4. Check anonymous and edge denial. Signed-in Crew and Gate get 403 on private reports. To exercise historical outage safely, stop the private API on a disposable study and change the historical database location only by moving the closed database aside together with any WAL/SHM companions, or use the outage test below. Ordinary work uses the operational store. The combined `/api/v1/health/ready` remains compatible with earlier phases and checks both stores. `/api/v1/health/operations-ready` checks operational readiness independently.

```powershell
.\.venv\Scripts\python.exe -m skyconnect.reporting export
.\.venv\Scripts\python.exe -m skyconnect.reporting export
.\.venv\Scripts\python.exe -m skyconnect.reporting status
# After the incremental SC371 event and with continuous nightly worker stopped
.\.venv\Scripts\python.exe -m skyconnect.reporting run --once
.\.venv\Scripts\python.exe -m skyconnect.reporting run --once
try { Invoke-RestMethod 'http://127.0.0.1:8010/api/v1/ops/reports/status' } catch { [int]$_.Exception.Response.StatusCode } # 401
try { Invoke-RestMethod 'http://127.0.0.1:8011/api/v1/ops/reports/status' } catch { [int]$_.Exception.Response.StatusCode } # 404
.\.venv\Scripts\python.exe -m pytest -v
```

### Metrics and API contract

All dates are **event occurrence dates in America/New_York**. They can differ from a flight's scheduled date. Counts use only validated events belonging to the Miami pilot. Daily and range values use the same definitions. Range-level distinct flight counts are recalculated across the selected period.

| Metric | Source event and predicate |
| --- | --- |
| `flight_status_updates` | Count `flight.status_changed` |
| `delay_events` | Count `flight.status_changed` whose resulting status is `delayed` |
| `distinct_delayed_flights` | Count distinct opaque flight instances among delay events |
| `cancellation_events` | Count `flight.status_changed` whose resulting status is `cancelled` |
| `crew_assignment_creations` | Count `crew.assignment_created` |
| `crew_reassignments` | Count `crew.assignment_changed` |
| `staffing_shortage_events` | Count `crew.scheduling_issue_reported` with kind `no_eligible_crew` |
| `crew_rest_warnings` | Count `crew.rest_violation_detected` |
| `crew_concerns_reported` | Count `crew.scheduling_issue_reported` with kind `crew_concern` |
| `scheduling_issues_resolved` | Count `crew.scheduling_issue_resolved` |

All four endpoints are under `GET /api/v1/ops/reports/` and use the authenticated Operations session. `daily` returns daily rows, range metrics and export status. `summary` returns range metrics and status. `status` has no date arguments. `daily.csv` returns the current daily snapshot as UTF-8 with BOM. Date-based endpoints require inclusive `start=YYYY-MM-DD&end=YYYY-MM-DD`, for 1–90 days. Example: `/api/v1/ops/reports/daily?start=2026-12-04&end=2026-12-05`. Zero values are explicit. `ever_exported` distinguishes an empty period from an unexported store. Operational coverage counts are optional and separate from the historical metric snapshot.

### ETL scheduling and recovery

- The command `export` runs one bounded batch. Defaults are 1,000 rows, Miami midnight and a 60-second worker poll. Use `--limit`, `--at HH:MM` and `--poll`, or the `SKYCONNECT_REPORTING_BATCH`, `SKYCONNECT_REPORTING_AT` and `SKYCONNECT_REPORTING_POLL` environment variables. Limits are 1–5,000 rows per execution and 1–3,600 seconds per poll.
- A nightly worker catches up the latest due Miami period, with one successful bounded export per period. It skips earlier missed dates as scheduling slots. The incremental export still accounts for older unpublished-to-history events in sequence. Repeat manual export to drain a backlog above the batch size. Manual export leaves nightly eligibility intact. During a skipped wall-clock threshold, the first poll after the jump is eligible. A repeated DST hour shares one date key.
- The worker locks only the historical writer during export. It closes the read-only operational snapshot before writing historical facts. A failed batch leaves the previous successful watermark and all prior records intact. If storage permits, a sanitized failure is recorded after rollback. Unavailable historical storage can prevent failure recording. Historical v1 facts and metrics retain their original fields. Incomplete legacy history is excluded from reports. A positive successful v1 watermark or conflicting ID/sequence fails explicitly.
- Counts describe immutable events. Staffing shortage events do not measure open crew slots. Rest warnings use fictional rules. No delivery-performance, production airline, financial, fuel, gate-utilization or baggage metrics are included in Phase 7.


## Phase 8 independent verification

Use a fresh fictional study. Run from the repository root in PowerShell.

```powershell
.\.venv\Scripts\python.exe -m pytest -v -W error
.\.venv\Scripts\python.exe -m pytest -v -W error tests/test_gate_legacy.py::test_disposable_three_store_backup_restore_and_delivery
node --test tests/phase8_browser.test.mjs
```

The Node check uses built-in modules and checks browser-script behavior through a small simulated DOM. A real browser and Tk walkthrough complement it. The restore test creates disposable Pytest directories, never points at an existing study, and asserts versions 5/2/1, integrity, foreign keys, business and audit rows, legacy HTTP reads, two historical facts at watermark 2, and recovery of one pending delivery without duplicate notices.

### Live study and clients

Reuse the Phase 5 loopback startup procedure and Phase 7 worker commands with a new `var/phase8-study-01` location and a fresh credential file. Initialize and seed both SkyConnect stores, run the crew fixture generator, and set up the separate legacy reservations store. Use `--no-access-log` on the Uvicorn commands for the private API and legacy simulator to keep arbitrary request URLs out of diagnostic output. Use the same study environment in each terminal. The private API, edge, legacy simulator, dispatcher, reporting worker and desktop remain the existing processes.

1. Sign in to Crew and Gate separately. Open a protected view, stop the private API, and click **Sign out**. Sensitive results should clear before the timeout. Verify the unconfirmed server sign-out message. Restart the API, wait through a polling interval, and reload the same tab. Explicit sign-in should still be required. Repeat with the API available for confirmed server logout.
2. Sign in to Operations and open **Crew scheduling** for SC245. Select the captain slot and Demo Captain Vale. Stop the private API and click **Refresh**. The last retrieved staffing should be marked stale. Select **Save offline draft** and enter a fictional reason. Inspect the unsubmitted revision, current crew and proposed crew. Try **Review and submit draft** while stale. It should require refresh. Discard and recreate to verify discard.
3. Restore the API. A process restart expires the in-memory session and intentionally clears the draft once the client receives the authorization failure. To verify reconnect with the draft intact, pause the desktop connection while keeping the API process alive, for example by using an approved local network disconnect that blocks the desktop route. Alternatively reproduce the exact no-write, refresh, conflict and explicit-confirmation path with `tests/test_crew_scheduling.py::test_reviewed_offline_draft_uses_revision_and_exact_receipt`. In a live preserved session, refresh, review current and proposed values, explicitly confirm, and check that one audit and outbox record were created. Make a conflicting authorized assignment in a separate Operations session first to exercise stale reconciliation.
4. Inspect the diagnostic commands below. While the historical or legacy service is unavailable in a disposable study, operational readiness should remain usable if the operational store is healthy. The combined readiness check covers the operational and historical stores. Check legacy availability separately.

```powershell
Invoke-RestMethod http://127.0.0.1:8010/api/v1/health/operations-ready
Invoke-RestMethod http://127.0.0.1:8010/api/v1/health/ready
Invoke-RestMethod http://127.0.0.1:8012/api/v1/health/ready
.\.venv\Scripts\python.exe -m skyconnect.events status
.\.venv\Scripts\python.exe -m skyconnect.events failed
.\.venv\Scripts\python.exe -m skyconnect.reporting status
```

Keep operator diagnostics local. The four event counts describe published deliveries in pending, retry, completed and terminal states. The reporting status shows freshness and export backlog. Keep SQLite databases, credential files and backups restricted to the local operator account, and provision new demo credentials separately after restore. The three stores have separate ownership. Stop all writers during a manual study backup and use SQLite's backup API for each file, including any committed WAL content. A quiescent local backup does not establish distributed transactional consistency, geographic recovery or an uptime guarantee.

### Manual fallback and reconciliation

If auto scheduling is unavailable while the API is operational, use the existing authorized **Assign selected candidate** workflow. If the private API is down, consult marked last-retrieved information where available and record operational intent on paper with the authority and time. Example fictional record: SC245, captain slot, proposed Demo Captain Vale, revision 1, 10:10 Miami time, reason “fictional roster substitution,” recorded by Demo Operations. Treat it as unconfirmed. Restore service, retrieve authoritative records, compare the current revision and assignment, explicitly approve or discard the proposal, and submit through the existing audited workflow. Keep the paper record according to the operator's procedures. This is a documented fallback. The SQLite exercise verifies data recovery independently of any operational adoption of the paper procedure.

The local demonstration uses loopback HTTP and fictional data. Production needs TLS with Secure cookies, encryption at rest, managed credentials, network isolation, protected security audit retention, geographic recovery and availability guarantees, and evidence against applicable cybersecurity and privacy requirements. Security should own quarterly deployment audits, Operations and Database Administration should own recovery, and rollout leadership should assign support and escalation coverage.


### Phase 8 study settings in each PowerShell session

If diagnostics report an uninitialized operational database or unavailable historical store, first check the current terminal's study configuration. Use the same values used to start the verified study, especially SKYCONNECT_DATA_DIR, SKYCONNECT_LEGACY_DB, SKYCONNECT_LEGACY_KEY_FILE, SKYCONNECT_PRIVATE_PORT and SKYCONNECT_LEGACY_PORT. Retry against the existing study before considering initialization. P8-ISSUE-001 was resolved this way without touching the databases. See TESTING_LOG.md for the independent verification results.


## Phase 9 checkpoint 5 correction verification

Use the existing `var/phase9-demo-01` settings and credentials. Restart the private API and relaunch Tk from the updated workspace. Point `SKYCONNECT_DATA_DIR` at the existing `var/phase9-demo-01/skyconnect` path and use the same ports and legacy settings as before. Do not run initialization, seed or account setup against this study.

1. Sign in to Operations, open **Crew scheduling**, select SC245 and click **Refresh**. Expect **3/3 fully staffed**, confirmed duty **13:30–16:45 UTC** on all three rows, proposed duty **18:30–21:45 UTC**, and **Review required for proposed duty** naming Vale, Linden and Aspen with the availability reason. Each slot should show a review marker without candidate selection.
2. Refresh again. Read `GET /api/v1/ops/flights/demo-245/crew` with an Operations session to compare `duty`, `warnings` and `revised_conflicts`. Use read-only SQLite inspection to verify flight version 2, scheduling revision 6, four assignments (three active), one resolved issue, six crew audit rows, six crew outbox rows, one flight audit row and one flight outbox row remain unchanged.
3. In Crew, the existing Rowan demo account should show no SC245 warning after his replacement. Verify affected-user and public isolation with the disposable Python tests below. The fixture maps the Crew role to each affected assignee and checks that only the owned warning appears. Keep the original account mappings unchanged.
4. The disposable tests also verify stale and ineligible rejection, revised rest warnings alongside confirmed warnings, and clearing after a compatible estimate. The JavaScript check verifies Crew rendering and single display of a shared reason. Record live observations separately from fixture results and stop for checkpoint 5 review.

```powershell
.\.venv\Scripts\python.exe -m pytest -v -W error tests/test_crew_scheduling.py -k 'delayed_duty_warns or revised_duty_reuses'
node --test .\tests\phase8_browser.test.mjs
```


## Current final demonstration runbook

Use Python 3.11 or newer with Tkinter, PowerShell, and Node.js for the JavaScript test. Standalone Python 3.12.10 with native Tkinter 8.6.15 was independently verified. If the existing environment points to a missing executable, stop its processes, preserve it under an unused backup name such as `.venv_backup`, and create a new environment using a working standalone interpreter. Keep backups out of Git. Run from the repository root:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e '.[test]'
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -c "import tkinter; root = tkinter.Tk(); print(root.tk.call('info', 'patchlevel')); root.destroy()"
```

Use the environment-creation command only for a fresh or replaced venv. The native Tk verification did not need the earlier Tcl/Tk overrides. Preserve `var/phase9-demo-01`. For a new rehearsal, choose a fresh unused directory such as the one below. Set the same values in **every** service and diagnostic terminal. Run the setup block once, against the fresh study only.

```powershell
$skyDemo = Join-Path (Get-Location) 'var\final-demo-01'
$env:SKYCONNECT_DATA_DIR = Join-Path $skyDemo 'skyconnect'
$env:SKYCONNECT_LEGACY_DB = Join-Path $skyDemo 'legacy\reservations.sqlite3'
$env:SKYCONNECT_LEGACY_KEY_FILE = Join-Path $env:SKYCONNECT_DATA_DIR 'legacy.key'
$env:SKYCONNECT_PRIVATE_PORT = '8010'
$env:SKYCONNECT_LEGACY_PORT = '8012'
$env:SKYCONNECT_REFRESH_SECONDS = '5'
```

```powershell
if (Test-Path -LiteralPath $skyDemo) { throw 'Use a new unused demonstration directory.' }
.\.venv\Scripts\python.exe -m skyconnect.data.crew_demo
.\.venv\Scripts\python.exe -m skyconnect.private_api.demo_accounts --prompt
.\.venv\Scripts\python.exe -m skyconnect.legacy seed
.\.venv\Scripts\python.exe -m skyconnect.legacy key
```

Use fictional credentials for `crew.demo`, `gate.demo` and `ops.demo`. If masked input is unavailable during fresh setup, use the same demo-accounts command without `--prompt` and keep its generated output private. Passenger is anonymous. Keep credential files and service keys out of the submission.

Run each command in its own terminal with the environment above:

```powershell
.\.venv\Scripts\python.exe -m uvicorn skyconnect.legacy.main:app --host 127.0.0.1 --port 8012 --no-access-log
.\.venv\Scripts\python.exe -m uvicorn skyconnect.private_api.main:app --host 127.0.0.1 --port 8010 --no-access-log
.\.venv\Scripts\python.exe -m uvicorn skyconnect.web.public_edge:app --host 127.0.0.1 --port 8011
.\.venv\Scripts\python.exe -m skyconnect.events run
.\.venv\Scripts\python.exe -m skyconnect.desktop
```

Passenger opens `http://127.0.0.1:8011/`. Crew and Gate open `http://127.0.0.1:8010/crew` and `http://127.0.0.1:8010/gate`. Use separate browser profiles for staff roles. Check private health at port 8010 with `/api/v1/health/live`, `/api/v1/health/ready` and `/api/v1/health/operations-ready`. Legacy health at 8012 provides `/api/v1/health/live` and `/api/v1/health/ready`.

1. Confirm SC245 and SC371 are seeded, with Rowan assigned to SC245. Auto-schedule SC245, observe the fictional rest warning, replace Rowan with eligible Vale, and record issue resolution separately. Show the audit and outbox evidence and Rowan's scoped schedule.
2. Delay SC245 to `2026-12-10T19:30:00Z`. Refresh the Operations crew board and compare confirmed duty 13:30–16:45 UTC with proposed duty 18:30–21:45 UTC. Revise the estimate to `2026-12-10T18:30:00Z` and observe the dynamic warnings clear with confirmed duty preserved.
3. In Gate, show status, gate and staffing, SC245 inventory 180/144/36 and MIAGT1 connection information. Demonstrate read-only legacy access. Gate reassignment, fulfillment and payment mutations are outside the prototype. A delayed itinerary with unavailable arrival information can report an insufficient-information result.
4. Stop only the dispatcher, commit a fictional SC371 delay, and show the updated board with no new notice yet. Restart the dispatcher, inspect delivery status and perform one manual historical export. Show the dashboard/CSV for the Miami date of event occurrence, which can differ from the flight date. Demonstrate rejection and failure through the existing isolated tests or a safe service outage.
5. Stop the study processes when finished. To repeat, assign a new unused study directory and seed it independently. Preserve previous studies.

```powershell
.\.venv\Scripts\python.exe -m skyconnect.events status
.\.venv\Scripts\python.exe -m skyconnect.events failed
.\.venv\Scripts\python.exe -m skyconnect.reporting export
.\.venv\Scripts\python.exe -m skyconnect.reporting status
.\.venv\Scripts\python.exe -m pytest -v -W error
node --test .\tests\phase8_browser.test.mjs
```

This sequence combines independently verified workflows and the latest Passenger polling observation. It is a reproducible rehearsal plan and was not observed as a single uninterrupted run. The service layout, synthetic data and timing results describe a local prototype. Confirmed crew duty is preserved until authorized reconciliation, offline drafts are session-scoped, the legacy API is read-only and the analytics are descriptive and bounded. Production deployment, airport integration, regulatory compliance, geographic failover, payment processing and throughput remain outside the verified scope.
