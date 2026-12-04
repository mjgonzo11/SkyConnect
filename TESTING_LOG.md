# Testing log

## Phase 0 — architecture review, 2026-12-03

| Check | Expected | Actual | Issue or corrective action |
| --- | --- | --- | --- |
| Assignment review | Read the architecture, decision log and traceability matrix, and inspect embedded visuals | Reviewed extracted PDF text and the four embedded visuals on pp. 8, 10, 13 and 17 | Shell Python alias was unavailable and the bundled runtime lacked PyMuPDF. Used bundled Python with pypdf and Pillow, with UTF-8 text output. |
| Documentation verification | Five required files, nine design sections, AD-01–06 and all source SC IDs, with no application files | Passed. A bundled Python check verified exactly five Markdown deliverables, nine numbered proposal sections, six decision records and exact coverage of all 20 distinct SC IDs extracted from the PDF. | No corrective action required. This check verified document structure and ID coverage. |
| Application tests | Begin only after development approval | No application tests run | No application files exist for this phase. |

Future phases should record commands or procedures, expected and actual results, failures, corrective actions and retest outcomes.

## Phase 0 — approval review, 2026-12-03

| Check | Procedure | Expected | Actual and corrective action |
| --- | --- | --- | --- |
| Assignment 2 source review | Extract all 11 pages with bundled Python and pypdf. Inspect all 12 embedded diagrams with Pillow. | Identify requirements and explicit workflow details. | Reviewed three normative requirements and diagram branches. Recorded the confirmation, issue reporting, external freshness and fulfillment gaps in traceability and architecture. |
| Reconciled documentation | Run a bundled Python assertion check on the root files, extract normative requirement sentences and SC IDs from the PDFs, and compare against the traceability file. Check both prompt headings, owner approval, Phase 1 criteria and the five AGENTS.md references. | Exactly six Markdown files, exact match for the three Assignment 2 sentences and all 20 Assignment 3 IDs, and complete documentation markers. | Passed. All listed assertions completed successfully. |
| Application tests | No application execution in Phase 0. | No application tests run. | No application tests run. |
| Local Git preparation | Stage the six documentation files and run `git diff --cached --check`. | Six staged files and no whitespace errors. | Default sandbox staging failed on the Git index lock. The escalated local staging command succeeded and the staged whitespace check reported no errors. Git author identity was unset. Use a one-command Codex identity for the documentation commit. |

## Phase 1 — Git preparation, 2026-12-03

- Ran `git status --short --branch`, `git log -1` and `git remote -v`. Observed main, the original Phase 0 commit and author, and no remote.
- Ran `git check-ignore` on representative environment, cache, credentials, SQLite and temporary paths. Each matched an ignore rule. A second check left representative SQL schema, Python seed and example environment paths trackable.
- Ran `git diff --check`. No whitespace errors were reported. Git warned of future line-ending normalization in the Markdown files.
- At preparation time application tests were pending. The owner subsequently postponed repository-specific identity setup.

## Phase 1 — implementation verification

| Check | Procedure | Actual result |
| --- | --- | --- |
| Install editable project | Create the project virtual environment and run `python -m pip install -e '.[test]'` in it | Passed after approved local execution. Default sandbox DNS could not resolve PyPI. Python 3.12.16, FastAPI 0.165.1 and Pytest 9.2.0 were used. |
| Initialize and seed | Run `python -m skyconnect.data --seed` twice from the project root | Both commands exited 0 and reported the operational and historical SQLite paths. Pytest additionally confirmed repeatability and preservation of existing status edits. |
| Automated verification | Run `python -m pytest -q -W error` in the virtual environment | Final run passed all 10 checks in 0.98 s. Checks include liveness/readiness, missing or incompatible database handling, database separation, seed idempotence, FK/unique/check constraints, rollback and configuration override. |
| Live startup and health | Run Uvicorn with the README module, host and port. GET both health routes over loopback. | Uvicorn responded with HTTP 200 and `{"status":"ok"}` for liveness, and HTTP 200 and `{"status":"ready"}` for readiness. Default sandbox loopback requests failed with socket permissions. Approved local execution succeeded. |

The initial strict Pytest collection failed on Starlette's deprecation warning for its TestClient using HTTPX. Switched to direct HTTPX ASGITransport and reran with warnings treated as errors.

## Phase 1 — independent student verification, 2026-12-03

Source is the project owner's report in P1-STUDENT-VERIFY-001. The student performed these checks with ChatGPT guidance, after the AI-assisted implementation verification above. Environment was Windows, Python 3.12.16, Pytest 9.2.0 and Git 2.56.1.windows.1. The student reported a clean working tree on `main` before verification.

| Check | Procedure | Expected | Student-reported result |
| --- | --- | --- | --- |
| Repository | Inspect directory structure, tracked files, documentation and Git history | Phase 0 and Phase 1 documentation and implementation history present | Observed `f18c222`, `6176f3f` and `0d59d48`. |
| Schema | Review `operational.sql`, `historical.sql` and `database.py` with guidance | Separate relational schemas and documented SQLite safeguards | Confirmed keys, checks, uniqueness, indexes, transactions, schema versioning, read-only connections and WAL. Observed 10 operational tables and 3 historical tables. |
| Database | Inspect both files twice through read-only connections and check integrity and foreign keys | Identical counts, healthy databases, and an empty historical store before export | Both inspections returned identical counts. Both integrity checks succeeded and neither returned foreign-key violations. The repeatable seed test also passed. |
| API | Launch FastAPI locally and execute both health endpoints in Swagger | HTTP 200 and expected JSON for each | `GET /api/v1/health/live` returned 200 and `{"status":"ok"}`. `GET /api/v1/health/ready` returned 200 and `{"status":"ready"}`. The student reported capturing screenshots of the docs and successful responses. No screenshot files were supplied for this entry. |
| Automated tests | Run `.\.venv\Scripts\python.exe -m pytest -v` | All 10 foundation tests pass | 10 collected, 10 passed, 0 failed, 100% success in 0.93 s. Covered health, database separation, repeatable seeding, foreign keys, uniqueness, flight status validation, rollback, config overrides and historical constraints. |

| Operational table | Rows | Historical table | Rows |
| --- | ---: | --- | ---: |
| airports | 3 | daily_metrics | 0 |
| crew_assignments | 1 | export_runs | 0 |
| crew_availability | 3 | historical_events | 0 |
| crew_duty_blocks | 1 | | |
| crew_members | 3 | | |
| crew_qualifications | 3 | | |
| crew_slots | 6 | | |
| flights | 2 | | |
| gate_assignments | 2 | | |
| gates | 2 | | |
| **Total** | **26** | **Total** | **0** |

The student located Git and temporarily updated the PowerShell PATH when Git was initially unavailable. The student navigated to the repository after PowerShell opened elsewhere and corrected the second terminal's working directory to access the virtual environment. These corrections required no application source changes. Permanent Git PATH configuration remains unverified.

## Phase 2 — AI-assisted implementation checks

| Check | Procedure | Actual result |
| --- | --- | --- |
| Regression and new tests | Run `.\.venv\Scripts\python.exe -m pytest -q -W error`. | **22 passed in 6.20 s**, including all 10 Phase 1 regressions and 12 new cases. Checked role separation, wrong credentials, logout, expired sessions, crew identity scoping, public projections, outage handling, desktop processing and hashed credentials. |
| Browser automation | Run separate live private and edge Uvicorn processes on 8010 and 8011. Drive Chromium through all three web pages, sign into crew and gate, assert fixture rows and sign out. Stop the private server and open the passenger page. | Passenger displayed SC245 and gate D24. Crew displayed its SC245 assignment. Gate displayed D24. Both staff sign-outs returned to sign-in. Passenger displayed the service-unavailable message and the edge returned HTTP 503. |
| Actual Tk window and HTTP | Open an operations Tk window, invoke sign-in against the live private API and inspect the table. Click sort, edit the filter, inspect summary, stop the backend and refresh. | Retrieved two flights. Sort reversed the listing and ATL filtering produced one row with a matching summary. After backend shutdown, refresh showed an outage message and kept the filtered row under a last-retrieved warning. |
| AI visual review | Inspect captured Chromium screenshots at the desktop viewport after each page loads. | Reviewed passenger, crew and gate views for readable flight data, nav selection, Miami identification and placeholder wording. |

Port 8000 was occupied during the first live check. Verified on 8010/8011 and documented those ports. Tkinter imported successfully but initially could not load Tcl's init script from the packaged WindowsApps runtime. Copying the matching Tcl/Tk scripts to the ignored local data directory and setting `TCL_LIBRARY` and `TK_LIBRARY` allowed the Tk window to launch. The README includes the workaround. No database structures changed.

## Phase 2 — independent student verification

The owner reported these observations on December 3, 2026, local time, under P2-STUDENT-VERIFY-001. The student performed the checks with ChatGPT guidance. Screenshots were provided during student verification. Their filenames and repository locations were not verified.

| Check | Student procedure | Student-observed result |
| --- | --- | --- |
| Repository and environment | Inspect structure, README, status and history. Install dependencies, initialize both SQLite stores, run the seed command and start both services. | Clean `main`, two commits ahead of `origin/main`, at `b035812` with `872b6b4` in history. Python 3.12.16, Tkinter 8.6, existing demo accounts, private API on 8010 and passenger edge on 8011. |
| Passenger | Open the guest board and inspect the browser Network panel. | SC245 and SC371 showed routes, gates, scheduled status and local times without sign-in. Fetch returned HTTP 200 in 28 ms, with 0.5 kB transferred. |
| Crew | Sign in, inspect duty details and open the gate workspace under the crew session. | Only SC245 was shown, with Captain role and duty start and end. SC371 was absent. The gate workspace displayed an access denial. |
| Gate agent | Sign in, inspect the board and check the browser Network panel. | SC245 and SC371, with D22 and D24. Fetch returned HTTP 200 in 14 ms, with 0.5 kB transferred. |
| Operations desktop | Launch Tkinter, sign in, search for ATL and select delayed status. | Two flights loaded. ATL showed SC245 and one of two flights. Delayed showed zero of two. Manual graphical sorting was inconclusive. The automated sorting test passed. |
| Desktop outage | Stop the private API, refresh, and continue using local filters and counts. | Connection failure and last-retrieved warnings appeared. Retrieved data remained available in memory for filtering and summarization. |
| Passenger outage and recovery | Keep the edge running while the private API is stopped, then restart the private API manually and refresh. | The passenger page remained accessible and displayed an unavailable warning. Both flights returned after refresh. Crew and gate outage behavior was outside the student verification completed. |
| Direct HTTP and authorization | Use PowerShell to check health, login, session role, protected routes and logout. | Liveness `ok`, readiness `ready`, anonymous Operations HTTP 401, valid crew login and role `crew`, authorized schedule returned SC245, crew-to-gate HTTP 403, logout succeeded, post-logout crew request HTTP 401, invalid password HTTP 401. |
| Independent automated run | Run `.\.venv\Scripts\python.exe -m pytest -v`. | **22 collected, 22 passed, 0 failed in 7.40 s**, including 10 Phase 1 and 12 Phase 2 cases. Phase 1 covers health, configuration, database separation and constraints, seed repeatability and rollback. Phase 2 covers authentication and sessions, role access and crew scope, public projection and edge, service errors, desktop local processing, and credential hash storage. |

The two browser request measurements are local observations only. The outage checks exercised manual recovery and in-memory retention.

### Student source review with ChatGPT assistance

Reviewed `skyconnect/desktop/model.py`, `skyconnect/desktop/api.py`, `skyconnect/web/public_edge.py`, `skyconnect/web/assets/workspace.js`, `skyconnect/private_api/views.py`, and `skyconnect/data/views.py`. The review covered local filtering, searching, sorting and counts, separate HTTP communication, asynchronous browser requests, the passenger edge allowlist, server role checks, session-derived crew identity, parameterized crew SQL, and read-only database access. The reviewed client components communicate through HTTP. The review was limited to the listed files.

### Issues and corrective actions

- **P2-ISSUE-001.** Tkinter initially raised a TclError for a missing usable `init.tcl`. The student copied the bundled scripts to ignored `var/tcl` and set `TCL_LIBRARY` and `TK_LIBRARY` for the terminal session. Launch succeeded on retry. No source change was required.
- The demo passwords were initially unavailable. Access was subsequently established. The recovery procedure was unspecified.
- The edge was initially unavailable during the outage exercise. The student restarted the edge with the private API still stopped, then verified the unavailable message and manual recovery.
- Some punctuation appeared incorrectly encoded in PowerShell. The source-file encoding was outside the student's verification.

## Phase 3 — AI-assisted verification, 2026-12-04

| Check | Procedure and expected outcome | Actual result |
| --- | --- | --- |
| Regression and command suite | Run `.\.venv\Scripts\python.exe -m pytest -q -W error` with isolated databases. | Phase 1 and 2 regression-only run passed 22 tests. Full retest passed **39 tests in 22.01 s** with 0 failures, including 17 new cases. Covered authentication, malformed inputs, invalid transitions, exact and conflicting replay, stale versions, observation ordering, terminal states, public-field allowlist, rollback, migration, restart and refresh configuration. |
| Atomicity and migration | Inject a trigger that rejects the outbox insert. Upgrade a populated v1 operational copy and re-run initialization. | Failure returned 503 and rolled back the flight change and audit insert. Removing the trigger allowed the original request to succeed. Upgrade retained edited flight data, crew, gates and historical metrics. Operational schema moved to v2 and historical stayed v1. |
| Connected clients | Use a Tk window and Chromium against separate loopback Uvicorn servers on 18130/18131 with a one-second interval. Submit SC245 from the Tk dialog. Inspect the rendered browser tables. | Operations confirmed the delay. Passenger, Crew and Gate showed the change through polling. Crew showed only SC245. Browser visual inspection checked the updated status, estimate and retrieval/confirmation time labels. Reduced crew table padding after the initial screenshot revealed horizontal clipping. |
| Feed HTTP integration | Invoke the independent demonstration against SC371 using its local bearer key. | Valid 200, exact duplicate 200, stale 409 and invalid 422. The operations desktop displayed the feed change through polling. |
| Availability and durability | Stop the private API while leaving the edge running. Observe all browsers and desktop. Attempt a disconnected desktop edit. Restart the private API and reauthenticate staff. | All four clients showed outage warnings with last-retrieved information. The disconnected update showed an error and left the confirmed row unchanged. Passenger recovered without sign-in. Staff recovered after sign-in. Two audit rows and two pending events persisted. |

The live checks used disposable fictional data and the existing Tcl/Tk path workaround. Polling was exercised at a one-second configuration without a production latency benchmark. AI visual review used browser screenshots. The desktop check exercised an actual Tk window and inspected widget values.

Phase 3 independent student verification is **pending**. See the Phase 3 exercise in [README.md](README.md).
