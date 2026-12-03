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
