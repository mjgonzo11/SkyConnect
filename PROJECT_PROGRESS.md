# Project progress

Phase 0 and Phase 1 are approved. Assignment 2 and 3 traceability is reconciled. The Phase 0 commit is f18c222844918e3427a1edf034af142221998d85. Phase 1 foundation was independently verified. The student completed Phase 2 independent verification on 2026-12-03, recorded under P2-STUDENT-VERIFY-001. Phase 3 approval is pending.

| Phase | State | Deliverable |
| --- | --- | --- |
| 0 | Architecture accepted, documentation verified | Assignment review, architecture, five project logs and repository instructions |
| 1 | Implemented and independently verified by the student on 2026-12-03 | FastAPI health, configuration, two SQLite stores, Miami fixtures and test suite. Implementation commit `6176f3f230fc49dd42f6411126d1c3242714e258` |
| 2 | Implemented and independently evaluated | Passenger, crew and gate web clients, Tkinter operations board, basic authentication, role permissions and an HTTP API boundary. Implementation commit `872b6b4fb8678a543587f47455b256d03fe122fe` |
| 3 | Proposed, awaiting approval | Flight status commands, durable events, simulated feed and notification handling |
| Later | Planned | Automated crew scheduling, gate/legacy workflows, historical reporting, offline recovery, monitoring and the Miami disruption demo |

## Open items

- The repository-specific author identity is configured. The verified private GitHub remote exists. Phase 2 is prepared as a local commit for the student's review.
- Obtain authoritative definitions for SC-145476, SC-133254 and SC-133555 if needed. Neither supplied assignment defines them.
- Confirm the course label before submission and document the gaps between simulated and production protection, availability and crew rules.

See [architecture decisions](ARCHITECTURE_DECISIONS.md) and [traceability](REQUIREMENTS_TRACEABILITY.md) for details. Ten automated tests passed and both HTTP health endpoints were verified.

Phase 1 independent student verification confirmed both Swagger health responses, 10 passing tests in 0.93 s, and repeatable read-only inspections showing 26 operational rows and zero historical rows. The historical store remains empty pending export. See the [student verification results](TESTING_LOG.md).

Phase 2 independent student verification included all four client launches, direct authentication and authorization checks, passenger outage recovery after manual restart, desktop in-memory outage handling, and 22 passing tests in 7.40 s. Manual graphical sorting and crew and gate outage behavior remain unconfirmed by the student. Desktop timeout responsiveness is a potential improvement. Production isolation, HTTPS, high availability, automatic failover, and persistent offline storage remain outside the verified scope. See the [Phase 2 verification evidence](TESTING_LOG.md).

## Student observations for future phases

| Planned phase | Observation |
| --- | --- |
| Proposed Phase 3 | Validate UTC timestamps consistently at operational write boundaries. Persist operational events and distribute them asynchronously. Add audit tracking for authorized flight changes. |
| Later crew work | Detect crew scheduling conflicts, validate prototype rest rules and audit manual crew overrides. |
| Later gate and integration work | Prevent overlapping gate assignments, audit authorized manual gate changes and integrate with legacy-owned booking, ticketing and inventory through APIs. |
| Later history and recovery work | Export operational history and review audit handling for manual reconciliation. |

These are follow-up observations from the student review. Permanent PowerShell Git PATH configuration remains unverified.

## Earlier Phase 1 proposal

Establish the three local HTTP environment boundaries, private FastAPI foundation, relational SQLite migrations, distinct historical database, fictional Miami seeds, authentication, role and resource scoping, liveness/readiness, and correlated audit records. Include a minimal authenticated legacy read contract and a public allowlist. Add setup and test instructions. Full flight workflows, dispatcher and SSE, crew automation, gate features, desktop tooling and historical export follow in later phases.

### Earlier proposed acceptance criteria

These checks reflect the initial plan. P1-FOUNDATION-001 narrowed the current increment to the foundation, health and databases. Authentication, audit and HTTP service boundaries carry forward.

1. A documented local setup starts the public edge, private API and legacy simulator as separate loopback processes. An authenticated private-to-legacy fixture read succeeds. Direct calls with missing credentials are rejected, and the public edge exposes only allowlisted routes.
2. Migrations and seed commands run on an empty workspace and can be repeated without duplicating fixture rows. OLTP and historical files are separate, and foreign-key violations are rejected. Seed data is fictional and centered on MIA.
3. Pytest verifies invalid login, session expiration and logout, anonymous denial, wrong-role denial and cross-record or airport denial on protected routes. A permitted action produces a correlated audit entry and stored credentials and logs omit plaintext secrets.
4. Liveness and readiness behave as documented when the private database is available or unavailable. The README provides reproducible startup, test and shutdown steps.
5. The five project records capture the prompt, scope, affected files, actual executed checks, issues and follow-ups. Feature requirements remain marked unimplemented until their workflows are exercised in later phases.

## Proposed Phase 3 scope and acceptance

Proposed scope is SC-126913 flight status. Build on the Phase 2 API and interfaces with authorized controller writes, audit, a separate simulated flight source, a durable asynchronous event bus, connected view updates and a mock notification consumer. Keep crew scheduling and full gate agent management in later phases. The earlier phase proposal assigned flight status and events to Phase 2. P2-CLIENT-SERVER-001 instead approved the client-server and interface increment, and the numbered Phase 3 proposal requires owner approval.

1. Passenger, crew and authorized operations views show confirmed flight status, delays, cancellations and published gate information. When the simulated feed is unavailable, show the last confirmed status and a visible freshness warning.
2. Authorized changes and simulated source updates validate and commit flight state, audit and outbox together. Tests cover unauthorized, stale, invalid and duplicate inputs and prove rollback preserves the previous state.
3. After commit, connected views refresh automatically. Reconnect restores the confirmed view. Capture real measured latency and compare to the classroom target only if approved.
4. Restart and injected delivery failures exercise durable retries and deduplication. Notification outcomes are observed at the simulated sink and tracked separately from update confirmation.
5. Verify the public API boundary, run automated tests and the local demo, update the five project records, and commit locally before the next approval checkpoint.
