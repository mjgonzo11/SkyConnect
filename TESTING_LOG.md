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

## Phase 3 — independent student verification, 2026-12-04

The following evidence was supplied by the student under P3-STUDENT-VERIFY-001. The student inspected a clean `main` two commits ahead of `origin/main`, with `905efb9` and `0c76647` present. The supplied prompt reports 1,124 insertions. In this documentation pass, `git show --shortstat --oneline 905efb9` reported 25 files, 1,122 insertions and 61 deletions for the implementation commit.

| Check | Student procedure and observed result |
| --- | --- |
| Migration | Inspected both databases before and after migration. Before, both were v1 with successful integrity checks, no foreign-key violations and 26 operational records across 10 tables. After, operational was v2 and historical remained v1. Existing counts were preserved, audit and outbox started empty, and integrity and foreign-key checks remained clean. |
| Automated tests | Ran the full local Pytest suite. **39 passed in 21.21 s**, including 22 regressions and 17 Phase 3 cases. Covered authorization, validation, version conflicts, replays, stale observations, transitions, migration preservation, client projections, and rollback from an injected outbox failure. No separate manual failure injection was performed. |
| Operations desktop | Updated SC245 (MIA–ATL) to delayed with reason “Weather hold at Miami.” Scheduled departure was Dec 10 at 9:30 AM EST and the estimate was 10:30 AM EST. Version 2 was confirmed at `2026-12-04T05:19:50.518958Z` with source `operations`. All four workspaces displayed the change. Crew still showed only SC245. |
| Feed integration | Generated the ignored local key and ran `.\.venv\Scripts\python.exe -m skyconnect.simulators.flight_feed demo --expected-version 1`. Valid returned 200 with duplicate false, replay returned 200 with duplicate true, stale observation returned 409, and invalid status returned 422. SC371 was delayed to Dec 10 at 11:20 AM EST, version 2, source `simulated_feed`, reason “Fictional feed reports a delayed departure,” confirmed at `2026-12-04T05:27:53.602918Z`. |
| Database consistency | Directly inspected the study database. SC245 and SC371 were delayed at version 2. Exactly two audit records existed, one from each source. Pending `flight.status_changed` events existed for `demo-245` and `demo-371`, each at aggregate version 2. Duplicate, stale and invalid requests added no records. |
| Restart | Accidentally stopped the public edge and later closed all application terminals. Restarted from `var\phase3-study-01` without reseeding or regenerating credentials. Operations showed both estimates and original confirmations. Reinspection showed both version-2 flights, audit records and pending events intact, and integrity returned `ok`. |
| Passenger polling | Chrome Developer Tools showed seven HTTP 200 requests, approximately five seconds apart, initiated by `workspace.js:50`. Local responses were 18–29 ms, about 0.7 KB per request and 4.8 KB total. Retrieval time advanced while confirmation times stayed fixed. Exact propagation latency and internal client polling intervals were outside the student's measurements. These local observations carry no production benchmark claim. |
| Private API outage and recovery | Screenshot evidence showed warnings in all four clients. Passenger and Gate retained both flights, Crew retained only SC245, and Operations retained both rows and its summary. The student reported recovery after restarting the private API. Staff sessions may require renewed sign-in. Separate browser sessions enabled the simultaneous Crew and Gate demonstration. |

### Scoped ChatGPT-assisted source review

The student supplied source using PowerShell `Get-Content`. Reviewed `skyconnect/data/flight_status.py`, `skyconnect/private_api/flight_status.py`, `skyconnect/data/sql/operational_v2.sql`, `skyconnect/data/database.py`, `skyconnect/simulators/flight_feed.py`, `skyconnect/web/assets/workspace.js`, `skyconnect/desktop/__main__.py` and `skyconnect/private_api/views.py`. The review covered transaction boundaries and rollback, idempotency, version checks, explicit transitions, migrations, authenticated simulator HTTP, role checks and session-derived crew scope. It also covered thin-client rendering, polling and temporary retention, and desktop filtering, sorting, summaries, background networking and confirmation before display. Protected read denials clear displayed data. The review was limited to those files.

### Issues and corrections

- **P3-ISSUE-001**, proposed and deferred. The Operations warning is partially clipped at the bottom of the window.
- A Python transaction example was pasted directly into PowerShell and returned a command-not-found error. This was a command-context issue and required no source change.
- Source review raised a possible stale display after a web logout request fails. The student did not reproduce it. Track it for Phase 8 security review.
- Restart and outage handling verified local durability and temporary retention. Persistent offline operation, offline edits, disaster recovery, automatic failover and production availability remain outside the verified scope.

## Phase 4 — AI-assisted verification, 2026-12-04

| Check | Procedure | Actual outcome |
| --- | --- | --- |
| Baseline regressions | Run `.\.venv\Scripts\python.exe -m pytest -q -W error` against isolated databases before adding Phase 4 cases. | 39 passed in 18.75 s. The prior migration assertion now expects the current operational schema version. |
| Full strict suite | Run the same command with `tests/test_crew_scheduling.py` included. | 52 passed in 42.61 s initially. Final retest after the desktop changes passed **52 in 40.73 s**, with 39 regressions and 13 new cases. |
| Rules and transaction evidence | Exercise multiple slots, workload and order, exact rest/duty boundaries, qualifications, availability, active membership, overlap and blocked flight states. Submit duplicates, conflicts, stale revisions and concurrent commands. Force an outbox exception after one intermediate write. | Tests preserved confirmed assignments on rejection, chose deterministic eligible staff, prevented duplicate or overlapping concurrent writes, and rolled back an entire auto run when the outbox insert failed. The v2 migration preserved the Phase 3 update and pending event. Replay and state survived a recreated backend. |
| Live Tkinter and Chromium | Start a private Uvicorn service on loopback with disposable seeded data and one-second polling. Sign in on both clients. Submit a crew concern in Chromium, review it and run scheduling and reassignment through the Tk controls. Stop the API and refresh. | Crew showed the rest warning and later the resolved concern and updated assignment view. Tk showed full SC245 and partial SC371, confirmed reassignment, and retained staffing with an outage warning. Browser retained last-retrieved data with a warning. SQLite contained pending crew events. Reviewed the Crew screenshot. Tk verification used a live window with widget-driven interaction and a supplied fictional review note. |

No application test failures were observed. The existing bundled Tcl/Tk path workaround was used. The final desktop retest covered the updated issue review column and controls. [Phase 4 verification walkthrough](README.md)

## Phase 4 — independent student verification, 2026-12-04

The following results were supplied by the student under P4-STUDENT-VERIFY-001, separately from the earlier AI-assisted tests.

| Check | Student-observed result |
| --- | --- |
| Automated suite | Ran `.\.venv\Scripts\python.exe -m pytest -v`. **52 passed in 42.36 seconds**, including 39 prior cases and 13 Phase 4 cases. |
| Migration and backup | Operational v2 upgraded to v3. Table counts and selected prior flight statuses, audit records and pending flight events were preserved. Integrity returned `ok`, with no foreign-key violations. Four new crew scheduling tables started empty and historical remained v1. The backup at `var\backup-before-v3-20261204-012041` had matching SHA-256 hashes for all six copied database and WAL/SHM files. Verification covered counts and selected values. |
| Fictional study setup | Used `var\phase4-study-01`, with 10-hour rest, 12-hour maximum continuous duty and five-second refresh. |
| Automatic scheduling and issues | SC245 filled all three positions and preserved Captain Rowan's assignment with a visible rest warning. SC371 filled one of four positions and created three shortages. Repeated scheduling produced no duplicate unresolved shortages. Candidate explanations covered missing qualifications, insufficient availability, overlap and excessive duty. Rowan reported a conflicting report time. Operations acknowledged and resolved it, and the Crew browser displayed states and notes. |
| Manual reassignment | Cedar was rejected for overlap. Vale was confirmed and Rowan's original assignment remained inactive. Operations explicitly resolved the rest issue after reassignment. Rowan's view showed no current assignments and retained availability and both resolved issues. |
| Authorization | Anonymous Operations and Crew requests returned 401. The edge scheduling path returned 404, and the public flight route returned 200 without private crew data. Crew could read its own schedule and got 403 for the Operations board and auto command. Gate got 403 for the Operations and Crew boards. Operations could read its board and got 403 for the Crew schedule. The student used PowerShell `Read-Host -AsSecureString` in place of `Get-Credential`. No application change was required. |
| Read-only study database | Operational v3, integrity `ok`, no FK violations. SC245 and SC371 both remained scheduled at flight version 1, with scheduling revisions 7 and 2. Five assignment records, four active and one inactive. Five issues, two resolved and three open shortages, with zero duplicate unresolved issues. Nine receipts, eight HTTP 200 and one HTTP 409. Twelve audits matched twelve pending crew events by audit ID and action. The fresh study had zero flight outbox rows. |
| Audit and staffing detail | SC245 had Vale, Linden and Aspen. SC371 had Cedar and three unfilled positions. Audit actions were three assignment creations, one assignment change, four issue reports, one acknowledgement, two resolutions and one rest detection. The comparison covered audit identifiers and action types. |
| Outage and restart | The Operations flight board and Crew browser kept retrieved information and showed warnings. A newly opened scheduling window showed a connection warning with no staffing data. After restart without reseeding, both flights retained staffing and issue states and Crew fetched its persisted data again. On a second outage, the already populated scheduling window kept three SC245 assignments and both resolved issues while showing a warning. |

The student supplied source outputs for targeted ChatGPT-assisted review of REST routes and role-specific views, sessions, v3 migration, interval rules, transactions and receipts, audit and outbox writes, Tkinter scheduling and browser behavior. The review corroborated deterministic server-side selection, role restrictions, separate revisions, assignment history, issue lifecycle, temporary retention and server-confirmed mutations. It was a scoped review.

## Phase 5 — AI-assisted verification, 2026-12-04

| Check | Procedure and expected outcome | Actual result |
| --- | --- | --- |
| Untouched baseline | `.\.venv\Scripts\python.exe -m pytest -q -W error` before file changes. | 52 passed in 26.59 s. |
| Early full suites | Run the strict baseline command with Phase 5 tests added. | 65 passed in 38.20 s, then 65 passed in 35.95 s. |
| Final regression correction | A later run hit the existing flight-transition test's unexpected 409. Keep feed timestamps strictly ordered and order same-clock manual updates by version. Add a fixed-clock test. | The failing run reported 1 failed and 65 passed in 36.41 s. A first rerun attempt used an invalid `--showlocals=no` flag and ran no tests. The corrected final command `.\.venv\Scripts\python.exe -m pytest -q -W error --tb=short` passed **67 tests in 36.88 s**, with 0 failed. Existing test assertions were unchanged. |
| Isolated legacy storage and contracts | Verify initialization, credentials, real loopback HTTP, seat totals, booking scope, timeout and malformed upstream responses. Run the CLI `init`, `seed`, `key`, then repeat seed and key setup. | Passed. The added cases verified untouched SkyConnect database bytes during legacy initialization and separate ownership, authenticated HTTP after private shutdown, missing and sold-out inventory, invalid/unknown booking, connection boundaries, delay, cancellation, missing times, role denial and edge isolation. CLI repeat preserved the key. |
| Independent service and Chromium integration | Start three separate Uvicorn processes on disposable loopback ports 18150/18151/18152 and use Chromium to exercise all three Gate functions. Stop legacy, retry each lookup, restart it and repeat inventory. Stop the private service and call legacy directly. | Passed. Operations remained usable during outage. Seats and itinerary displayed their unavailable states. The browser observed available and sold-out inventory, sufficient and absent connections, missing and invalid references, prior-result clearing on lookup changes and logout, and recovery. Legacy served authorized inventory after the private service stopped. |
| AI visual review | Inspect captured Chromium screenshots of Operations, Seats and Connections. | The initial Connections screenshot clipped the source column. Enabled table text wrapping and keyboard scroll focus, reran Chromium and inspected the updated layout. |

Local HTTP results are prototype integration evidence.

## Phase 5 — independent student verification, 2026-12-04

The student supplied the following evidence under P5-STUDENT-VERIFY-001. This run is separate from Codex's automated and Chromium checks above.

| Check | Student-observed result |
| --- | --- |
| Git and regression testing | Reviewed `cdda3d7` and `d79d2df`, with clean `main` two commits ahead of `origin/main`, and passed the whitespace check. Ran `.\.venv\Scripts\python.exe -m pytest -v`: **67 passed in 58.71 s**, including 52 regressions and 15 Phase 5 cases. Reviewed version ordering for same-timestamp manual writes and strict feed ordering. A manual wall-clock rollback test was not performed. |
| Previous phase preservation | The Phase 3 and Phase 4 operational stores remained v3, with integrity `ok` and zero foreign-key violations. Phase 3 retained two delayed flights, two audits and two flight events. Phase 4 retained five assignments, five issues, 12 crew audits, 12 crew events and nine receipts. Both historical stores remained v1 with empty historical tables. Checked counts and selected values. |
| Isolated startup | In `var/phase5-study-01`, ran private 8010, public 8011 and legacy 8012 independently, with a two-second legacy timeout, 45-minute connection threshold and five-second refresh. Legacy and private health passed. The passenger page returned 200 after replacing an unsupported HEAD request (405) with GET. |
| Gate Operations | SC245 MIA–ATL showed D22, 9:30 AM EST scheduled and 1/3 staffed. SC371 MIA–SJU showed D24, 10:10 AM EST scheduled and 0/3 staffed. Only aggregate staffing was shown. |
| Seats | SC245 showed 180 capacity, 144 reserved, 36 available. Business totals were 20/14/6 and Economy 160/130/30, in that order. SC371 showed 160/160/0 and sold out, with 16 Business and 144 Economy all reserved. The student also retrieved SC245 via authenticated legacy HTTP. The authenticated `demo-999` request returned 404 via the API. Changing flights cleared the prior result. |
| Itinerary | MIA001 was sufficient at 45 min, TIGHT1 required review at 25 min, MISSED was potentially missed at −25 min, NODATA had insufficient information, MIA002 had no connection, and MIAGT1 was sufficient at 110 min. ABSENT and AWAY01 returned booking not found. The legacy database confirmed AWAY01 exists with no Miami segment. Reference changes and failed lookups cleared previous results. |
| Dynamic integration | Operations delayed SC245 with `2026-12-10T15:30:00Z` and “Weather hold at Miami.” Gate and Passenger showed the delay and 10:30 AM EST estimate while the scheduled departure remained 9:30 AM EST. SC371 stayed scheduled. MIA001 showed the delayed departure with no estimated arrival and an insufficient-information assessment. Exact refresh propagation latency was not measured. |
| Authorization | Anonymous Gate Operations and inventory returned 401. The edge returned 404 for all three Gate routes. Legacy inventory returned 401 for missing or invalid credentials. Crew and Operations got 403 and Gate got 200 on Gate Operations and inventory. Anonymous itinerary with valid input returned 401. Authenticated itinerary role restrictions were outside the separate manual check. |
| Outage and recovery | With legacy stopped, Gate Operations and Passenger remained available. SC245 retained its delay, estimate, gate, staffing and reason. SC371 seat lookup reported unavailable rather than sold out, and MIA001 reported unavailable. Neither lookup showed prior results as current. After restarting legacy, SC245 returned 36 seats, SC371 returned sold out and MIA001 returned an itinerary with insufficient arrival information. Retrieval timestamps advanced. |

**P5-OBS-001.** Anonymous itinerary requests with an empty object and then the incorrect ChatGPT-suggested field `booking_reference` both returned 422. Source review confirmed that FastAPI validates the model before entering the handler. Correcting the field to `reference` with MIA001 produced 401. The Gate role is required before legacy retrieval, and no unauthorized data was disclosed. Authentication and validation ordering can be reviewed in Phase 8.

### Final student database inspection

All three separate study stores passed integrity checks and returned zero foreign-key violations. The operational v3 counts were 3 airports, 1 crew assignment, 3 availability records, 1 duty block, 3 crew members, 0 crew events, 3 qualifications, 0 crew audits, 0 crew issues, 0 crew receipts, 6 slots, 1 flight audit, 2 flights, 2 gate assignments, 2 gates and 1 flight outbox event. SC245 was delayed at flight version 2 and scheduling revision 2, with estimate `2026-12-10T15:30:00.000000Z` and the weather-hold audit. SC371 was scheduled at version and revision 1 with no estimate.

Historical v1 had 0 daily metrics, 0 export runs and 0 historical events. Legacy v1 had 7 bookings, 4 cabin rows, 7 flight inventory rows, 12 itinerary segments and 1 passenger. Inventory totals matched the observations above. AWAY01 and MIA002 had one segment each, and MIA001, MIAGT1, MISSED, NODATA and TIGHT1 had two each. These checks cover integrity, selected consistency and database separation.

### Targeted ChatGPT-assisted review

The student supplied the Gate API, adapter and contracts, connection policy, operating projection, legacy service/store/schema, service-key helper and Gate browser source. The review covered role and credential checks, fixed-loopback transport, timeout and response-size limits, validated contracts, read-only parameterized queries, database ownership, Miami scope, server-side connection assessment, aggregate staffing, lookup invalidation and text rendering. A suspected missing SQL closing statement was present when checked with `Get-Content -Tail`. PowerShell displayed some encoding artifacts, while the browser screenshots showed the corresponding text correctly. No frontend encoding defect was established. This was a scoped source review.

## Phase 6 — AI-assisted verification, 2026-12-04

| Check | Procedure | Actual result |
| --- | --- | --- |
| Untouched baseline | Run `.\.venv\Scripts\python.exe -m pytest -q -W error --tb=short` before editing. | **67 passed in 63.00 s**. Clean main matched origin/main at the approved checkpoint. |
| New and regression tests | Run `.\.venv\Scripts\python.exe -m pytest -q -W error --tb=short` after implementation. | Initial run **78 passed in 41.58 s**. Final run **79 passed in 42.48 s**, including 67 regression and 12 new cases. Prior migration tests explicitly target v3 so their assertions remain intact. The new v3-to-v4 test covers preserved producer rows, audits, assignments and receipts, repeat initialization, foreign keys and v1 companion stores. |
| Delivery and role checks | Use temporary files, a fixed clock, an injected outbox-consumer write failure, and concurrent dispatcher threads. Exercise the HTTP notification and read APIs. | Verified qualified event IDs, atomic publication, attempt rollback on interruption and partial failure, idempotent effects, stable ordering at equal timestamps, stream blocking, unrelated progress, retry after restart, dead-letter replay, permanent rejection, role claims, historical recipient omission, read persistence and user isolation. |
| Four-process live exercise | Launch private API, edge, legacy and dispatcher as independent Windows processes with disposable SQLite data and loopback ports 18160–18162. Exercise Chromium and the real Tkinter notification window. | Passenger, Gate and Rowan received SC245 notices. Chromium confirmed read state after reload and private data clearance on sign-out. Tkinter read state persisted through the API. SC371 committed with dispatcher stopped; its notice appeared only after dispatcher restart, without reaching unassigned Rowan. Rest warning and crew assignment notices reached the appropriate feeds. All five deliveries completed with 13 unique notifications. Gate inventory and itinerary still returned successful responses. |
| Visual review | Inspect captured Crew and Passenger notification panels. | Observed role-specific content, event/retrieval times and the Crew read indicator. Desktop verification used the actual Tk window and inspected widget state. |
| Student migration walkthrough dry run | Execute the README backup and migration block against a disposable v3 seed. Run the dispatcher once and failed commands against the copy. | Selected rows preserved and integrity checks passed. The copy reached operational v4 with historical v1. The empty queue reported zero publications or attempts and no failures. The populated migration case is covered by the automated suite. |

The live exercise used the existing Tcl/Tk environment workaround and deliberately terminated only the dispatcher for the outage check. No application test failures occurred. These are Codex-run checks. Independent student verification is pending.

## Phase 6 — independent student verification, 2026-12-04

P6-STUDENT-VERIFY-001 records student-executed commands and manual checks separately from Codex implementation checks. Source inspection was ChatGPT-assisted and scoped to the supplied files and assertions.

| Checkpoint | Student evidence |
| --- | --- |
| 1. Git comparison | Clean main two commits ahead of origin/main. Reviewed a413c6a, 7ea6855 and baseline 35a3f02. Combined diff had 26 files, 2,241 insertions and 30 deletions. Whitespace check passed. The migration tests explicitly selected v3 and retained their assertions. |
| 2. Phase 5 v3 migration | Separate backup and working copy retained two flights, one crew assignment, one flight audit and one flight outbox event. Crew audit, receipt and outbox counts remained zero. |
| 3. Phase 4 v3 migration | Backup and working copy retained two flights, five assignments, five issues, 12 crew audits, nine receipts and 12 crew events. Flight audits and outbox remained empty. Both copies reached operational v4 and historical v1, with repeatable initialization, integrity ok and no FK violations. Original stores remained v3. Compared selected records. |
| 4. Full automated suite | 79 passed in 40.87 s, including 67 existing and 12 Phase 6 cases. |
| 5. Targeted automated subset | Collected all 12 Phase 6 cases. Five passed and seven were deselected in 1.67 s. Covered bounded publication/interruption, retry ordering, dead letters, replay, unrelated streams and three invalid-event cases. These tests are part of the 79. |
| 6. Isolated environment | Used var/phase6-study-01/skyconnect and separate legacy/reservations.sqlite3, private 8010, edge 8011, legacy 8012, independent dispatcher, three browsers and Tkinter. P6-ISSUE-001: masked setup using demo_accounts --prompt failed in the student's PowerShell. Existing noninteractive generation worked. Underlying input issue was undiagnosed. |
| 7. SC245 notification | Operations delayed SC245 to 2026-12-10T15:30:00Z for Weather hold at Miami. All four appropriate audiences received it, including Rowan. Passenger saw no internal scheduling data. |
| 8. Read state | Rowan marked SC245 read and the flag survived refresh and sign-out/sign-in. Gate and Operations read states were independent. Same-role multi-user isolation was tested automatically. |
| 9. Dispatcher outage | Only the dispatcher was stopped. SC371 committed with estimate 2026-12-10T16:20:00Z and reason Aircraft maintenance inspection. Passenger and Gate boards updated and old notices remained available. The new event stayed in the outbox without a notice. |
| 10. Dispatcher recovery | Restarted against the same data without reseeding. SC371 notified Passenger, Gate and Operations. Rowan was excluded. SC245 read state remained and no duplicate appeared. Inspected database state before and after. |
| 11. Crew scheduling notices | Exercised concern, acknowledgement, resolution, auto staffing, rest and shortage detection, reassignment and rest resolution. SC245 staffed 3/3, SC371 staffed 1/4 with three shortages, and Vale (demo-c12) replaced Rowan. Operations got scheduling notices and Rowan received removal. No crew events went to public or gate. Found 12 crew audits and 12 crew outbox events, five assignments with one inactive, and five issues with two resolved. Intermediate totals were 14 completed deliveries and 29 notifications. |
| 12. Stream ordering | With dispatcher off, committed SC245 v3 scheduled (Weather conditions temporarily improved.) and v4 delayed (Additional weather hold required.), estimate 2026-12-10T15:30:00Z. Both were unpublished until restart. SC245 stream positions were 2, 3 and 4 at flight:1, flight:3 and flight:4. Both new events reached public, gate, Operations and demo-c02/c03/c12, excluding Rowan. Verified stored order and distribution, with source and tests supporting delivery ordering. Exact delivery timestamps were not measured. |
| 13. Repeat processing and final persistence | Two once commands each printed Published 0; delivery attempts 0. The failed command returned []. State stayed unchanged. Final counts were 4 flight and 12 crew outbox rows, 16 publications, 16 completed deliveries, 16 attempts and zero replays. There were 41 notices (17 Crew, 16 Operations, 4 Gate and 4 Public), one read and zero duplicate groups or outstanding failed deliveries. Integrity ok and FK violations []. SC245 was delayed v4 and SC371 delayed v2. All deliveries succeeded in this controlled exercise. |
| 14. Eight live HTTP checks | Edge public limit 5 returned 200. Edge Crew, Operations and Gate each returned 404. Anonymous private Crew, Operations and Gate each returned 401. Private public limit 101 returned 422. Authenticated cross-role, ownership and same-role read isolation were automated checks. |
| 15. Targeted source review | Reviewed operational_v4.sql, database.py, bus.py, projections.py, the notification router and assertions in all 12 new test cases. Confirmed commit-time crew snapshots, qualified IDs, uniqueness, transactional completion and savepoint rollback, backoff, transient replay and stream order, scoped projections and ownership, parameterized SQL, personal reads, immediate transactions, interruption rollback, FK checks, WAL and transactional migrations. |

Checkpoint 16 is the documentation review, whitespace and authorized-file checks, and local verification commit that closes this record. The student again observed unchanged confirmed duty intervals after departure estimate changes. See ARCHITECTURE_DECISIONS.md for Phase 9 follow-up and P6-OBS-001 through P6-OBS-012. No blocking defect was reported within scope.

## Phase 7 — AI-assisted verification

| Check | Procedure | Actual result |
| --- | --- | --- |
| Clean baseline | Run `.\.venv\Scripts\python.exe -m pytest -q -W error --tb=short` before implementation. | **79 passed in 70.06 s**, clean main matched origin/main at the approved checkpoint. |
| First complete suite | Run the same command with the new migration, ETL and report tests. | 96 passed and one failed in 48.70 s. The existing historical v1 constraint case inserted four values into the newly expanded six-column table. Pinned that test's initialization to historical v1, kept its assertion, and added a separate v2 constraint test. Earlier migration targets were also pinned and the unsupported-schema sentinel was changed. |
| Final suite | Rerun `.\.venv\Scripts\python.exe -m pytest -q -W error --tb=short` after the compatibility and Miami scope checks. | **98 passed in 47.58 s**, including all 79 regressions and 19 Phase 7 cases. Covered both migrations, equal publication times and overlapping producer IDs, atomic numbering, exact metrics and period distinct counts, late arrivals and DST, rejection, failure/recovery, concurrent exports, nightly restart, HTTP role scoping, CSV and optional coverage. |
| Live Tk and isolated services | Run independent private API, public edge, legacy and event dispatcher on disposable loopback services at 18170–18172. Submit authenticated flight and crew mutations. Run the reporting CLI in a separate process. Open the real Tk window through widget-driven verification. | Four initial facts produced one delay, two assignment creations and one rest warning. Repeat export added zero. Displayed values matched API results, and the desktop save handler wrote a CSV byte-for-byte equal to the API CSV. The test supplied an isolated output path in place of the save dialog. A second flight committed and notified with ETL absent, then the nightly check caught up exactly once. |
| Historical outage | Make historical storage temporarily unavailable in the disposable live study. | Reporting returned 503 while operational readiness, public flight board, notifications, and both legacy Gate lookups remained available. Automated tests additionally verified Crew and Gate views, flight and crew mutations, and operation when the coverage source is unavailable. |
| Populated migration walkthrough | Run the README copy and migration commands using SQLite read-only backup of the Phase 6 study, with a new ignored working directory. Export twice and inspect the actual full occurrence-date metrics. | Selected rows were preserved. First export accepted 16, rejected zero and reached watermark 16. Second accepted zero. Dec 4 Miami metrics in README order were **4, 3, 2, 0, 3, 1, 3, 1, 1, 2**. The original study was left intact. |

The live desktop run used the earlier Tcl/Tk path workaround and exercised a real Tk window. It was not a separate manual visual audit. Independent Phase 7 student verification remains pending.

## Phase 7 — independent student verification, 2026-12-04

Source: P7-STUDENT-VERIFY-001. These are student observations and student-executed tests. The targeted source review was ChatGPT-assisted. Earlier Codex results above remain separate.

| Checkpoint | Evidence |
| --- | --- |
| 1. Git and scope | Clean main, two commits ahead of origin/main. Identified 8a85f07 and 9941624 against 413d769. The student and documentation pass both observed no whitespace errors in the Phase 7 range. |
| 2. Migration and backup | Study var/phase7-study-01/skyconnect advanced operational v4 to v5 and historical v1 to v2. Legacy stayed unchanged. Student compared rows in all 21 pre-existing operational tables, preserved historical tables, and found the Phase 6 originals and backup logically unchanged. Repeat initialization, integrity and FK checks passed. All 16 bus events had unique sequences. The live historical v1 store started empty. Populated v1 and legacy reconciliation were tested separately in isolated automated fixtures. |
| 3. Regression | Student ran .\.venv\Scripts\python.exe -m pytest -v -W error. Initial 98 passed in 75.81 s. Final 98 passed in 73.26 s, zero failed, with 79 regressions and 19 Phase 7 cases. |
| 4. First export | 16 accepted, zero rejected, watermark 16. Zero awaiting publication or export. |
| 5. Facts and metrics | The student inspected the historical facts and the ten Miami occurrence-date metrics for December 4, 2026. Values are listed below. |
| 6. Repeat export | No additional events were accepted on repeat. Facts, metrics and watermark 16 were preserved without duplication. |
| 7. Dashboard | The student inspected historical metrics, date range, freshness, backlog, selected-event bars and the daily table in Operations. |
| 8. CSV | Saved and inspected a seven-day CSV for Nov 28–Dec 4, 2026. Eleven columns covered the date and ten metrics. Dec 4 matched the independently inspected totals. Further privacy and consistency checks were automated. |
| 9. Incremental export | The first additional event raised watermark and historical count to 17. Status updates increased from four to five. All other metrics stayed unchanged. |
| 10. Authorization | Live anonymous requests to status, daily, summary and daily.csv each returned 401. Automated checks covered authenticated Crew/Gate 403, Operations access, invalid dates 422, edge isolation 404, daily/CSV equivalence, excluded sample booking reference and CSV no-store. |
| 11. ETL restart | The second event was generated with reporting stopped. The student saw one awaiting publication and watermark 17. After publication, reporting run --poll 5 accepted one, rejected zero and reached 18. Reporting run --once returned already_exported for 2026-12-04 at watermark 18. Interruption and abandoned-run recovery were simulated through isolated tests. |
| 12. Historical outage and recovery | The student backed up the 18-fact historical database and checked integrity. With apps stopped and no WAL/SHM companions, the student renamed the file for the outage exercise. Liveness 200, combined readiness 503, Operations readiness 200 and public flights 200. The desktop stayed accessible and historical data showed an unavailable message and dashes. Reversing the rename restored the reports and combined readiness 200. The automated fixture separately verified operational reads and writes, scheduling, publication and notifications without history, and historical reports with the operational source unavailable. |
| 13. Invalid events and rollback | Isolated tests accounted for one accepted and three rejected events with controlled codes, excluded sample private fields, rejected non-Miami facts and negative sequenced metrics, and preserved the watermark after a write failure or interruption. Abandoned run recorded an interruption. Incompatible v1 watermark, event ID and sequence conflicts failed explicitly. Two local concurrent exporters serialized, and post-snapshot publications were deferred. Live study count and watermark stayed at 18. |
| 14. Timezone and nightly | Isolated tests covered all metrics, batches, late events, cross-day distinct flights, Miami midnight and both DST transitions, nightly restart and manual/scheduled independence. All five UTC date conversions passed using controlled timestamps. |
| 15. Source review | Scoped ChatGPT-assisted review covered the reporting router, export sequence, atomic allowlisted ETL, bounded source snapshots, history-only measures, separate readiness, desktop CSV snapshot gating and preserved legacy values. See architectural observations. |
| 16. Documentation and final Git | The student independently verified the original documentation commit `f3d0bb92866a034370c82ab8142774ade4f683c4`, including its author, five-file documentation scope, clean working tree, three-commit lead over `origin/main`, and passing Git diff checks. Inspection of the correction commit and GitHub synchronization remain pending. No regression tests were rerun for the correction. |

Targeted student executions (subsets of the 98 tests) were authorization 1 passed/18 deselected in 1.73 s, rollback/interruption 1/18 in 0.74 s, outage 1/18 in 1.59 s, invalid/privacy/rollback/reconciliation/concurrency 8/11 in 2.12 s, and aggregation/timezone/nightly 8/11 in 2.31 s.

| December 4 Miami metric | Initial | Recovered |
| --- | ---: | ---: |
| Flight status updates | 4 | 6 |
| Delay events | 3 | 4 |
| Distinct delayed flights | 2 | 2 |
| Cancellation events | 0 | 0 |
| Crew assignment creations | 3 | 3 |
| Crew reassignments | 1 | 1 |
| Staffing shortage events | 3 | 3 |
| Crew rest warnings | 1 | 1 |
| Crew concerns reported | 1 | 1 |
| Scheduling issues resolved | 2 | 2 |

Final student-confirmed status: ever_exported true, watermark 18, historical_events 18, legacy_events_excluded 0, rejected_events 0, awaiting_export 0, awaiting_publication 0. The latest run succeeded in nightly mode. It accepted one, rejected zero and had a null failure code. The preserved last successful export timestamp was 2026-12-05T01:55:29.233998Z. Restored integrity was ok with no foreign-key violations. This establishes local fault isolation.

### Student verification issues

- **P7-ISSUE-001.** The first incremental SC245 submission left its version, audit, outbox, bus and export sequence unchanged. The student successfully resubmitted it. The initial cause remained undetermined.
- **P7-ISSUE-002.** The account tool declined to overwrite the credential file and had no reset or force option. The student preserved the previous file as credentials.json.previous in the ignored Phase 7 study and used the existing utility to generate fictional replacements. Operations access returned. No application or database changes were needed.


## Phase 8 Codex verification

| Check | Procedure and expected result | Actual result |
| --- | --- | --- |
| Full strict regression | Run `./.venv/Scripts/python.exe -m pytest -v -W error`. Existing five workflow areas and three new Python tests pass. | **101 passed in 81.50 seconds** with loopback access enabled. Covered flight, crew, Gate, notifications and reporting. Two earlier sandboxed attempts were interrupted after no test completed. |
| Browser state regression | Run `node --test tests/phase8_browser.test.mjs`. Simulate successful, failed and expired sessions and late board responses in both roles. | **4 passed in 203.39 ms**. The first harness run lacked table methods and all four cases failed. Adding the table stubs yielded two passes and exposed a missing iterable FormData stub. Added that stub and reran. Real browser walkthrough remains for independent verification. |
| HTTP/security | Exercise wrong Origin, cross-site and same-site sibling metadata, null Origin, same-origin login, headerless logout, wrong role and sanitized validation and diagnostics. | Passed in the strict suite. Rejected requests could not create or revoke sessions. Private 401/403/422/204 responses carried no-store, and the tested logs omitted account name, password and session token. Existing legacy loopback, contract and access tests passed. |
| Crew draft | Exercise exact Tk callbacks with a real loopback API, injected client transport failure and an intact server session. Verify no authoritative offline submit, refresh, explicit approval, and sign-out. | Passed. Tk initially could not load packaged Tcl. Reused the documented local Tcl/Tk paths. Confirmed one audit record and one outbox record, then cleared the window and cookie jar on sign-out. The automated crew/API case also verified discard, stale rejection, explicit reconciliation and exact replay after an uncertain outcome. |
| Backup and restore | Run `test_disposable_three_store_backup_restore_and_delivery` within strict Pytest. Back up three closed, disposable source stores and restore to fresh directories using SQLite's backup API. Assert versions, integrity, FKs, business state, audit, legacy reads, historical state and pending delivery recovery. | Passed. Versions 5/2/1, integrity ok, no FK violations. Flight and crew state and audit records matched. Restored inventory returned 36 available and a restored itinerary produced a connection assessment. Two historical facts and watermark 2 persisted. One pending and one completed delivery became zero pending and two completed. A repeat dispatcher step produced no duplicate notices. Original delivery state was preserved. |
| Manual fallback | Document paper intent and authorized reconciliation procedure. | Procedure documented. The paper workflow itself has not been executed. |

These are Codex checks. The later independent verification section records student test execution and the live browser walkthrough.


## Phase 8 independent student verification

Source: P8-STUDENT-VERIFY-001. This record separates student live behavior, test execution and source review from earlier Codex verification.

| Checkpoint | Student evidence |
| --- | --- |
| 1. Baseline and scope | Clean main two commits ahead of origin/main. Range cc0c678..ae69669 changed 22 files, with 1,278 insertions and 83 deletions. Range whitespace check passed. Versions 5/2/1 remained unchanged. |
| 2. Regression | `./.venv/Scripts/python.exe -m pytest -v -W error` passed 101 in 83.63 s. `node --test ./tests/phase8_browser.test.mjs` passed 4 with zero failures in 183.2773 ms on Node v24.17.0. Total 105 passes across Python and JavaScript, including 3 new Python and 4 new JavaScript cases. |
| 3. Live browser logout | In the isolated `var/phase8-study-01` study, Crew and Gate cleared protected information after both successful logout and unavailable-API logout. Observed warning: “This workspace is signed out. Server sign-out could not be confirmed. Sign in again to continue.” Restart independently invalidated in-memory sessions. Reload required explicit sign-in and normal behavior resumed after authentication. Server revocation during the failed request was unconfirmed. |
| 4. Authorization and security tests | Anonymous Crew, Gate and Operations notifications and Operations reporting status each returned 401. Targeted auth, authorization, legacy and reporting tests passed 9, with 92 deselected, in 6.94 s. Source review confirmed origin and Fetch Metadata rejection, same-origin login, roles, invalidation, no-store and omission of selected sensitive values from captured logs. This was a scoped verification exercise. |
| 5. HTTP and monitoring | Live anonymous Operations notifications returned 401 with no-store, operations readiness 200 with no-store, and cross-origin logout 403 with no-store. Initial dispatcher counts were all zero and failed list empty. Initial reporting showed no export, watermark zero, zero events and zero publication/export backlog. Student reviewed middleware, authentication and legacy error handling. |
| 6. Offline draft | Live Operations kept Rowan as SC245 captain while preparing a stale-board draft for Vale with reason “Manual captain reassignment during temporary service outage.” Original revision was retained, stale submission was prevented and discard/recreate worked. Read-only inspection found one assignment, zero scheduling audit and outbox records, integrity ok and no FK violations. |
| 7. Reconnection and reconciliation | Live restart cleared the draft after session invalidation and required sign-in. Rowan remained confirmed. `./.venv/Scripts/python.exe -m pytest -v -W error tests/test_crew_scheduling.py::test_reviewed_offline_draft_uses_revision_and_exact_receipt` passed in 1.28 s. Student test execution and source review confirmed simulated preserved-session refresh, a competing revision and 409 without extra writes, explicit reconciliation, assignment to demo-c12, and exact idempotent replay with one additional audit and outbox row. The automated dialog was mocked. |
| 8. Restoration | `./.venv/Scripts/python.exe -m pytest -v -W error tests/test_gate_legacy.py::test_disposable_three_store_backup_restore_and_delivery` passed in 2.21 s. Student source review confirmed SQLite backup into fresh paths, versions 5/2/1, integrity and foreign keys, and equality of selected tables. Two historical facts and watermark 2 persisted. One pending and one completed delivery became two completed with no retry, terminal failure or duplicate notifications. Original state stayed unchanged. Fresh credentials and the legacy key were provisioned separately. Restored availability was 36 and MIAGT1 returned HTTP 200 with connections. |
| 9. Live smoke tests | All three readiness endpoints returned ready. SC245 was delayed to 2026-12-10T16:30:00Z with reason “Temporary weather delay at Miami.” Vale replaced Rowan with reason “Manual roster substitution for Phase 8 verification.” Gate showed Delayed, capacity 180, reserved 144, available 36, and MIAGT1 with connections. Dispatcher published 2 and attempted 2 deliveries. Final counts were pending 0, retry 0, completed 2, dead 0, and failed list empty. |
| 10. Documentation and synchronization | Pending student inspection of this documentation commit and GitHub synchronization. |

The live manual historical export succeeded with two accepted, zero rejected and watermark 2. Final status showed ever_exported true, last success 2026-12-05T04:26:07.940212Z, latest mode manual and status succeeded, accepted 2, rejected 0, failure code null, two historical events, zero excluded legacy events, zero rejected events, and zero awaiting export or publication.

**P8-ISSUE-001 · Resolved environment configuration.** Dispatcher initially reported “Initialize the operational study database before starting the dispatcher.” Reporting initially reported “Historical store is unavailable or requires migration.” The PowerShell session lacked the Phase 8 study settings. The student set SKYCONNECT_DATA_DIR, SKYCONNECT_LEGACY_DB, SKYCONNECT_LEGACY_KEY_FILE, SKYCONNECT_PRIVATE_PORT and SKYCONNECT_LEGACY_PORT for the existing study and reran both commands successfully. No source changes, initialization, migrations or data loss were reported.


## Phase 9 revised duty correction verification

| Check | Procedure and actual result |
| --- | --- |
| Student baseline before correction | Student reported 101 Python tests passed in 64.00 s and 4 JavaScript tests passed in 170.5905 ms. Student directly observed Vale's candidate rejection after the SC245 delay and independently confirmed revision 5 to 6. |
| Focused Python, disposable fixtures | `./.venv/Scripts/python.exe -m pytest -v -W error tests/test_crew_scheduling.py -k 'delayed_duty_warns or revised_duty_reuses'`. Initial 2 passed in 2.63 s. Final 2 passed in 2.56 s with 14 deselected, zero failures. Verified all three active slots' availability conflicts, read-only projection and correct staffing, archived/other-role isolation, stale and ineligible rejection, clearing on compatible proposal, and the additional rest-rule case with confirmed warnings preserved. |
| Full JavaScript | `node --test ./tests/phase8_browser.test.mjs`. 5 passed in 184.2771 ms, zero failures or skips. This includes the new Crew warning distinction, deduplication and clearing test in the simulated browser DOM. |
| Full Python | `./.venv/Scripts/python.exe -m pytest -v -W error`. 103 passed in 53.00 s, zero failures or skips. Used loopback-enabled execution for the existing integration fixtures. |
| Scope and pending evidence | No schema or trigger changes and no access to student database contents during Codex verification. Independent live Operations and Crew verification remains pending. The stock browser account maps to Rowan, so affected-identity checks use disposable fixtures rather than changing accounts in the existing study. |

Diff review caught the initial candidate SQL filter omission. The final focused and full runs completed after correcting it. No existing assertions were weakened.


## Phase 9 checkpoint 5 independent student acceptance

Source: P9-STUDENT-VERIFY-001. These are student-reported test results and live observations. Codex did not rerun the suites.

| Check | Student result |
| --- | --- |
| Baseline and diff review | Clean main two commits ahead of origin/main at 7415a2a, with implementation 4f98431. Git diff check passed. Student review found correction scope preserved and no weakened or removed existing assertions. |
| Independent regression | Python 103 passed in 53.63 s. JavaScript 5 passed in 176.1569 ms. Total 108, zero failures. |
| Preserved study before restart | SC245 delayed at 19:30 UTC, flight version 2, scheduling revision 6, operational schema v5. All four assignment IDs, crew IDs, intervals and active flags matched the earlier inspection. Integrity ok and no FK violations. |
| Live Operations | All eight criteria passed. SC245 remained fully staffed, 3/3. Proposed duty 18:30–21:45 UTC and confirmed duty 13:30–16:45 UTC. Vale, Linden and Aspen each showed a proposed-duty review warning. The summary named all three and gave the availability reason without candidate selection or horizontal scrolling. |
| Live private Crew | Rowan saw no current assignment, his availability and his resolved rest issue. He did not see the other three crew members' warnings. Positive affected-crew behavior was covered by controlled automated mappings and simulated browser responses. |
| Read-only refresh | Counts stayed at 4 assignments, 1 issue, 6 crew audits, 4 crew receipts, 6 crew outbox events, 1 flight audit and 1 flight outbox. |
| Clearance | Student entered 2026-12-10T18:30:00Z with reason “Revised departure estimate following improved weather conditions.” Proposed duty became 17:30–20:45 UTC. The three confirmed assignments stayed 13:30–16:45 and 3/3. Individual warnings and summary disappeared. Submitting an already confirmed state displayed an already-confirmed message. |
| Final database inspection | Delayed, flight version 3, scheduling revision 7, estimate 2026-12-10T18:30:00.000000Z. All four assignment rows matched the earlier inspection. Crew counts remained unchanged. Flight audit and outbox increased to 2 each. Integrity ok and no FK violations. |

Checkpoint 5 is complete. Independent stale scheduling request verification remains planned for checkpoint 8.


## Phase 9 checkpoint 6 independent Gate and legacy acceptance

Source: P9-STUDENT-VERIFY-002. All eight student acceptance steps passed in `var/phase9-demo-01`. The student checked that commit 160912f changed only the five approved documentation files, Git diff check passed, and main was clean and three commits ahead of origin/main. The existing 103 Python and 5 JavaScript passes are carried forward. No new regression results were supplied or run for this checkpoint.

| Check | Student evidence |
| --- | --- |
| Gate operations | SC245 MIA–ATL was delayed at D22, scheduled 9:30 AM EST and estimated 1:30 PM EST, with staffing 3/3 and the revised delay reason. SC371 remained scheduled at D24. |
| SC245 inventory | Legacy Reservations showed 180 capacity, 144 reserved and 36 available. Business 20/14/6 and Economy 160/130/30 reconciled with the totals. |
| SC371 inventory | Legacy Reservations showed 160 capacity, 160 reserved and zero available. Business 16/16 and Economy 144/144 reconciled with totals. Sold-out message was explicit. |
| Connections | MIA001, TIGHT1 and MISSED showed insufficient information under the current delay. MIAGT1 was sufficient at 110 minutes. NODATA was insufficient, MIA002 had no connecting flights, and ABSENT was not found. The itineraries incorporated the revised departure and did not substitute scheduled arrival for unavailable applicable arrival information. Airport-local EST and AST were observed. Earlier scheduled-state tight and missed outcomes remain Phase 5 evidence. |
| Legacy outage, screenshot-reviewed | SC371 seat lookup and MIAGT1 lookup showed their respective unavailable messages and cleared previous results. Gate workspace and notifications remained accessible. |
| Legacy outage and recovery, student-confirmed | Flight status, gates and staffing remained accessible. SC245 and SC371 inventory and MIAGT1 connection assessment recovered without restarting the private API. |

### Checkpoint 7 starting baseline

All three stores reported integrity ok and no foreign key violations, with schemas operational v5, historical v2 and legacy v1. SC245 remained delayed, flight version 3, scheduling revision 7, estimated departure 2026-12-10T18:30:00.000000Z. SC371 remained scheduled, flight version 1, scheduling revision 1, with no estimate.

| Store | Student-verified record counts |
| --- | --- |
| Operational | airports 3, bus_events 8, crew_assignments 4, crew_availability 8, crew_duty_blocks 3, crew_members 8, crew_outbox_events 6, crew_qualifications 7, crew_scheduling_audit 6, crew_scheduling_issues 1, crew_scheduling_receipts 4, crew_slots 7, event_deliveries 8, event_export_sequence 8, flight_event_crew 6, flight_status_audit 2, flights 2, gate_assignments 2, gates 2, notification_reads 0, notifications 25, outbox_events 2. |
| Historical | daily_metrics 0, export_runs 0, historical_events 0, historical_rejections 0. |
| Legacy | bookings 7, cabin_inventory 4, flight_inventory 7, itinerary_segments 12, passengers 1. |

Delivery counts establish record presence. Delivery states require separate inspection. Integrity and aggregate counts do not establish complete row-level equality.


## Phase 9 checkpoints 7–9 independent verification

Source: P9-STUDENT-VERIFY-003. All tests, live observations and database inspections below were performed or reported by the student. Codex reconciled the documentation and checked Git whitespace.

### Checkpoint 7 · Event delivery and history

**P9-ISSUE-001 resolved.** The student inspected pyvenv.cfg and confirmed that its base executable pointed to an unavailable Codex-managed WindowsApps runtime. The cause of its disappearance is unknown. The student installed standalone Python 3.12.10 with winget, preserved the old environment as `.venv_backup`, recreated `.venv`, and installed the project and test extras from pyproject.toml. Pip check reported no broken requirements. Native Tkinter 8.6.15 worked without prior Tcl/Tk overrides. The student restarted services without reseeding and regenerated forgotten demo credentials. No tracked application changes were needed. Recovery regressions passed 103 Python tests in 43.36 s and five JavaScript tests in 192.8383 ms with zero JavaScript failures.

| Step | Student evidence |
| --- | --- |
| Initial publication | Six crew and two flight events, eight completed deliveries, zero pending/retry/dead, empty failed list, one attempt and zero replays per delivery. The 25 notifications comprised 13 Crew, 8 Operations, 2 Gate and 2 Passenger. Event-time crew routing excluded Rowan from later flight delay notices after his removal. |
| Dispatcher stopped | SC371 committed delayed with estimate 2026-12-10T16:20:00Z. Passenger and Gate boards displayed the status. Flight audit/outbox counts rose to three each. Bus and completed deliveries stayed at eight, notices at 25, and no SC371 notice existed yet. |
| Dispatcher restarted | Completed rose to nine with zero pending/retry/dead and an empty failed list. Student confirmed the new Passenger and Gate notices. Other individual post-recovery recipients were not independently inspected. |
| First export | Nine source sequences and an empty historical store before export. Accepted nine, rejected zero, watermark nine and zero awaiting export or publication. Student inspected the Operations dashboard and CSV for Miami local date 2026-12-05. CSV contained one date row with eleven fields. |
| Repeat and integrity | Dispatcher once produced zero publications and attempts. Repeat export accepted/rejected zero and kept watermark nine. Nine historical facts, ten normalized daily metric rows, two export runs and 28 operational notifications. No duplicate notification identities or historical source sequences. SQLite integrity ok and no FK violations. |

| December 5 Miami metric | Value |
| --- | ---: |
| Flight status updates | 3 |
| Delay events | 3 |
| Distinct delayed flights | 2 |
| Cancellation events | 0 |
| Crew assignment creations | 2 |
| Crew reassignments | 1 |
| Staffing shortage events | 0 |
| Crew rest warnings | 1 |
| Crew concerns reported | 0 |
| Scheduling issues resolved | 1 |

### Checkpoint 8 · Negative testing and recovery

Unauthenticated private reporting returned 401 and the unsupported public edge route returned 404. The student confirmed authenticated Crew and Gate responses of 403, with no supplied command capture for those two checks. The student ran the isolated tests `tests/test_crew_scheduling.py::test_reviewed_offline_draft_uses_revision_and_exact_receipt` and `tests/test_flight_status.py::test_unknown_flight_and_transition_progression`. Each passed in 0.91 s. Stale revision and invalid transition checks used fixtures rather than additional invalid live commands against the study.

When the student stopped the private API, Passenger displayed flight information unavailable. The student confirmed similar behavior in the other clients and recovery of all four after restart and renewed authentication where needed. The interruption did not establish each desktop cache behavior anew. All three private health endpoints responded after restart: `/api/v1/health/live` returned ok and `/api/v1/health/ready` and `/api/v1/health/operations-ready` returned ready. Nine completed deliveries and nine historical facts were retained.

**P9-OBS-008 resolved in documentation.** The student tried `/health/ready` and received 404. OpenAPI and the private API source confirm the `/api/v1` prefix. Corrected the README's current readiness references and preserved the failed request in this record.

### Checkpoint 9 · Local performance and rehearsal

Live Passenger HTML reported a five-second refresh interval. The student measured HTTP response times on localhost against Passenger HTML and `http://127.0.0.1:8011/api/v1/public/flights`. All 120 requests succeeded. The 20-worker concurrent batch took 150.21 ms and checked the Miami hub and two returned flights.

| Measurement | HTML sequential | API sequential | API concurrent |
| --- | ---: | ---: | ---: |
| Requests / successful / failed | 50 / 50 / 0 | 50 / 50 / 0 | 20 / 20 / 0 |
| Minimum ms | 7.67 | 14.36 | 43.50 |
| Average ms | 13.13 | 27.54 | 79.90 |
| P95 ms | 25.47 | 33.26 | 113.45 |
| Maximum ms | 49.86 | 35.09 | 135.49 |

Sequential P95 results were below the proposed 500 ms classroom reference. HTTP retrieval timings measure individual responses. The separate Passenger update observation was approximately **4.3 seconds** after the SC371 revision to **2026-12-10T16:45:00Z**, meeting the approved **six-second** classroom target. This is one corrected, manually timed observation, with no instrumented commit-to-render boundary or statistical maximum. The small fictional read workload provides no sustained, production or concurrent-write result. Rehearsal evidence combines earlier independently verified workflows and this latest browser observation. No uninterrupted full rehearsal was reported.

Final student regression: `./.venv/Scripts/python.exe -m pytest -v -W error` returned **103 passed in 41.47 s**. `node --test ./tests/phase8_browser.test.mjs` returned **5 passed, 0 failed in 189.0589 ms**. Total **108 passed**. Final event state: ten completed, zero pending/retry/dead, empty failed list. Final export succeeded with one accepted, zero rejected, watermark ten. Reporting showed ten facts, zero rejected or legacy-excluded, zero waiting for export/publication, and last success 2026-12-05T20:07:05.689333Z. Student Git check found main clean, four commits ahead, and no whitespace errors.

Checkpoints 7–9 are independently complete. Under P9-CLOSURE-001, the student independently reviewed and approved the six-file reconciliation (582 insertions and 15 deletions before the closure update). The student reported passing Git whitespace checks and confirmed the README, architecture, traceability and evidence boundaries. Checkpoint 10 remains pending student verification of the local commit and GitHub synchronization. No tests were rerun for the documentation approval.
