# Project progress

Updated 2026-12-03. The owner accepted the Phase 0 architecture proposal and documentation framework and explicitly approved the approaches in the decision log. Assignment 2 and 3 traceability is reconciled. Application development is awaiting Phase 1 approval.

| Phase | State | Deliverable |
| --- | --- | --- |
| 0 | Architecture accepted, documentation verified | Assignment review, architecture, five project logs and repository instructions |
| 1 | Awaiting approval | FastAPI foundation, security, relational schema and fixtures |
| 2 | Planned | Flight status, event bus, passenger thin client and simulated notifications |
| 3 | Planned | Automated crew scheduling and authorized manual assignments |
| 4 | Planned | Gate agent functions and legacy/external API integration |
| 5 | Planned | Operations desktop, historical reporting, monitoring and recovery |
| 6 | Planned | Miami weather scenario, verification and course handoff |

## Open items

- Review the proposed pilot feature allocation and approve Phase 1 before implementation.
- Obtain authoritative definitions for SC-145476, SC-133254 and SC-133555 if needed. Neither supplied assignment defines them.
- Confirm the course label before submission and document the gaps between simulated and production protection, availability and crew rules.

See [architecture decisions](ARCHITECTURE_DECISIONS.md) and [traceability](REQUIREMENTS_TRACEABILITY.md) for details. Application implementation and application tests have yet to start.

## Proposed Phase 1 scope

Establish the three local HTTP environment boundaries, private FastAPI foundation, relational SQLite migrations, distinct historical database, fictional Miami seeds, authentication, role and resource scoping, liveness/readiness, and correlated audit records. Include a minimal authenticated legacy read contract and a public allowlist. Add setup and test instructions. Full flight workflows, dispatcher and SSE, crew automation, gate features, desktop tooling and historical export follow in later phases.

## Proposed Phase 1 acceptance criteria

These checks are project proposals derived from the architecture and phase scope.

1. A documented local setup starts the public edge, private API and legacy simulator as separate loopback processes. An authenticated private-to-legacy fixture read succeeds. Direct calls with missing credentials are rejected, and the public edge exposes only allowlisted routes.
2. Migrations and seed commands run on an empty workspace and can be repeated without duplicating fixture rows. OLTP and historical files are separate, and foreign-key violations are rejected. Seed data is fictional and centered on MIA.
3. Pytest verifies invalid login, session expiration and logout, anonymous denial, wrong-role denial and cross-record or airport denial on protected routes. A permitted action produces a correlated audit entry and stored credentials and logs omit plaintext secrets.
4. Liveness and readiness behave as documented when the private database is available or unavailable. The README provides reproducible startup, test and shutdown steps.
5. The five project records capture the prompt, scope, affected files, actual executed checks, issues and follow-ups. Feature requirements remain marked unimplemented until their workflows are exercised in later phases.
