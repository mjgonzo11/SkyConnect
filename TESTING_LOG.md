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
