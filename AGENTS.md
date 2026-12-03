# SkyConnect repository instructions

## Phase approvals

Start application implementation only after the project owner approves the phase. Present significant architectural changes for approval before implementation. Record approved decisions with their source prompt and keep AI recommendations explicitly labeled as proposals. Apply the approved choices and constraints in ARCHITECTURE_DECISIONS.md.

## Required development records

For every significant development prompt, preserve the original prompt verbatim, its objective, applicable requirement IDs, proposed approach, implementation summary, affected files, executed test procedures and actual results, identified issues, corrective prompts and resulting changes, and final outcome. Record genuine follow-up prompts verbatim. If no follow-up occurred, state that explicitly. Update the records during each phase, before declaring it complete.

- **AI_DEVELOPMENT_LOG.md** records prompts, objectives, implementation changes, issues, follow-ups and outcomes.
- **ARCHITECTURE_DECISIONS.md** records decisions, alternatives, rationale, limitations and requirement IDs, with owner approval status.
- **TESTING_LOG.md** records expected and observed results, exact commands or test procedures, failures, corrective actions and retests. Label checks as planned, not run, blocked, passed or failed according to actual execution.
- **REQUIREMENTS_TRACEABILITY.md** preserves source IDs and descriptions. Track planned coverage, implementation and verification independently. Record unresolved source gaps without inventing definitions or acceptance criteria.
- **PROJECT_PROGRESS.md** tracks phase status, blockers, limitations, planned work and approvals.

Use fictional Miami data and approved local simulation boundaries. Keep booking, ticketing and inventory ownership in the legacy systems. Do not publish the repository without project owner approval.
