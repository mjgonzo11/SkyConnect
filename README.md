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
