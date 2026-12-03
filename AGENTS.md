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

## Version control

Use the repository-specific owner identity for new commits. Preserve existing commit history and authors. Ask for approval before configuring a remote destination or publishing the repository. Publish only to the approved private GitHub repository, and push phase commits once the remote and publication are approved. Never rewrite history or force push without approval.

Before committing a phase, execute its tests, update the applicable project records, review the changes and Git status, and check staged content for sensitive data. Commit schemas, migrations and fictional seed generators. Keep credentials, local environment files, generated databases and temporary output out of Git.

Use a descriptive message naming the phase and implementation objective. Record the implementation commit hash in AI_DEVELOPMENT_LOG.md and PROJECT_PROGRESS.md with a follow-up documentation commit, since a commit cannot contain its own hash. Report the phase commit, branch and final working tree status.
