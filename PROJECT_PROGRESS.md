# Project progress

Phases 0–6 are complete within the agreed prototype scope. P7-STUDENT-VERIFY-001 records completed independent technical verification for Phase 7 (checkpoints 1–15). The student verified the original documentation commit. P7-DOC-CORRECTION-001 restored observations P7-OBS-007 through P7-OBS-010. P8-IMPLEMENT-001 confirms that Phase 7 independent verification and synchronization are complete. Phase 8 implementation, Codex verification and independent functional verification are complete. P9-ASSESSMENT-001 confirms the Phase 8 verified and synchronized baseline at 432f59b. Phase 9 is at 9 of 10 checkpoints. Phase 10 remains pending.

| Phase | State | Deliverable |
| --- | --- | --- |
| 0 | Architecture accepted, documentation verified | Assignment review, architecture, five project logs and repository instructions |
| 1 | Implemented and independently verified by the student on 2026-12-03 | FastAPI health, configuration, two SQLite stores, Miami fixtures and test suite. Implementation commit `6176f3f230fc49dd42f6411126d1c3242714e258` |
| 2 | Implemented and independently evaluated | Passenger, crew and gate web clients, Tkinter operations board, basic authentication, role permissions and an HTTP API boundary. Implementation commit `872b6b4fb8678a543587f47455b256d03fe122fe` |
| 3 | Implemented and independently verified within prototype scope | Flight status commands, simulated feed, polling, atomic audit and pending outbox. Implementation commit `905efb96e80d993e00ae341d1e38c60cd29d9c9d` |
| 4 | Independently verified and ready for prototype closure | Deterministic scheduling, manual reassignment, concern reporting and review, fictional rest warnings and pending crew events. Implementation commit `ecd96d38c5f6754c9a4b4998c3fa81a22a1b90e4` |
| 5 | Independently verified and accepted within prototype scope | Gate operations, cabin availability and connecting itineraries. Implementation commit `cdda3d7c33fbec953927fd9b5093d0d07095c47f` |
| 6 | Independently verified and closed within prototype scope | Persistent outbox publication, separate dispatcher, role-specific in-app notifications, retries, dead letters and replay. Implementation commit `a413c6abb7138edc1385789636b4c6a78c17834e` |
| 7 | Independently verified and synchronized per P8-IMPLEMENT-001 | Stable bus export sequence, historical ETL, Miami Operations analytics and CSV. Implementation commit `8a85f0746178a53b0127d0bfc1f57e1641eb7be9` |
| 8 | Independently verified and synchronized | Security and operational resilience at 432f59b |
| 9 | Checkpoints 1–9 complete | Student documentation review complete. Local commit verification and GitHub synchronization pending |
| 10 | Pending | Final portfolio and presentation |

### Phase 4 open issues and observations

| ID | Student observation and follow-up |
| --- | --- |
| P4-ISSUE-001 | Desktop warning, issue and review-note text can be clipped. |
| P4-ISSUE-002 | Operations candidate availability uses UTC. The Crew browser uses Miami local time. |
| P4-ISSUE-003 | The previous scheduling concern confirmation remains visible after reassignment. |
| P4-OBS-001 | Only populated scheduling windows retain staffing during an outage. A newly opened window requires the API. |
| P4-OBS-002 | Sequential deterministic scheduling does not optimize across all flights. |
| P4-OBS-003 | Delay changes the proposed duty interval. Existing assignments keep stored intervals. Review during integration testing. |
| P4-OBS-004 | Administrative issue resolution records a decision. Verifying the underlying correction requires separate evidence. |
| P4-OBS-005 | Desktop controls stay available during connectivity failures. Writes still require backend confirmation. |
| P4-OBS-006 | Source review raised possible stale data visibility after failed browser logout. Student reproduction is unconfirmed. Review in Phase 8. |

See [student verification evidence](TESTING_LOG.md) for the migration, authorization, staffing, outage, and test results.

Phase 5 student verification recorded 67 passing tests in 58.71 seconds, all three Gate views, dynamic operational overlay, authorization, legacy outage and restart, and selected database preservation. No blocking Phase 5 defect was identified. The seven Phase 5 observations remain open in the [architecture record](ARCHITECTURE_DECISIONS.md). Earlier desktop, integration and security observations remain open.

## Open items

- Phase 3 publication requires separate approval.
- Proposed P3-ISSUE-001, partially clipped Operations warning, is deferred. Exact propagation latency and internal polling intervals remain unmeasured by the student.
- Phase 8 addressed the Phase 4 logout-failure observation and added sanitized diagnostics and aggregate delivery counts. A separate operational health dashboard remains outside the approved scope. Preserve the crew duty interval interaction for Phase 9. Broader crew and gate workflows, production deployment, persistent offline operation and production failover remain future work.
- Use the original definitions for SC-145476, SC-133254 and SC-133555 recovered from Assignment 1 in Phase 8.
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

## Earlier Phase 3 proposal

The proposal below predates the approved P3-FLIGHT-STATUS-001 boundary. The approved phase stops at transactional outbox preparation and uses HTTP polling. Full distribution and notification retry are assigned to Phase 6, and audit expansion may occur in Phase 8.

1. Passenger, crew and authorized operations views show confirmed flight status, delays, cancellations and published gate information. When the simulated feed is unavailable, show the last confirmed status and a visible freshness warning.
2. Authorized changes and simulated source updates validate and commit flight state, audit and outbox together. Tests cover unauthorized, stale, invalid and duplicate inputs and prove rollback preserves the previous state.
3. After commit, connected views refresh automatically. Reconnect restores the confirmed view. Capture real measured latency and compare to the classroom target only if approved.
4. Restart and injected delivery failures exercise durable retries and deduplication. Notification outcomes are observed at the simulated sink and tracked separately from update confirmation.
5. Verify the public API boundary, run automated tests and the local demo, update the five project records, and commit locally before the next approval checkpoint.


## Phase 8 implementation

P8-IMPLEMENT-001 approved P8-D1 through P8-D4. Browser sign-out and API response handling, local diagnostics, a reviewable in-memory crew draft, and the disposable restore drill are implemented. Codex verification passed 101 strict Python tests and four Node browser-script tests, and exercised the real Tk Operations window against a loopback API. Operational v5, historical v2 and legacy v1 are unchanged. See TESTING_LOG.md for fault injection and the verified recovery results. P8-STUDENT-VERIFY-001 completed independent functional verification. Phase 9 requires owner approval.

Phase 8 implementation commit: 883778143190feec200294b1ce41b79bdca14666. Independent verification and synchronization were later confirmed in P9-ASSESSMENT-001.


## Phase 9 correction status

The student confirmed checkpoints 1–4 and identified P9-OBS-002 in checkpoint 5. P9-CORRECTION-001 authorizes the focused correction. Checkpoint 5 was accepted under P9-STUDENT-VERIFY-001. Checkpoint 6 was accepted under P9-STUDENT-VERIFY-002.

- P9-OBS-001 remains a desktop readability limitation. The proposed-duty reasons now wrap above the slot table.
- P9-OBS-002 is closed. Live Operations verified all three slot warnings and clearance. Live Crew evidence covers the negative privacy case, and positive affected-crew evidence remains automated.
- P9-OBS-003 was resolved through student verification that the flight scheduling revision trigger advanced the revision from 5 to 6. A live stale request remains a separate acceptance check.

Phase 9 correction implementation commit: 4f98431c08db0b571e8d7cd28fb4047c87117e88. Checkpoint 5 was accepted under P9-STUDENT-VERIFY-001.


At checkpoint 6 acceptance, Phase 9 reached 6 of 10 checkpoints (60%).

P9-STUDENT-VERIFY-002 accepted all eight Gate Agent and legacy steps. P9-OBS-007 is accepted within the read-only pilot. The testing log preserves the checkpoint 7 database baseline. The existing regression baseline is unchanged.


## Phase 9 consolidated checkpoint status

P9-STUDENT-VERIFY-003 independently completed checkpoint 7 (event delivery and history), checkpoint 8 (negative and recovery checks), and checkpoint 9 (local performance and rehearsal evidence). Final student regression passed 103 Python and five JavaScript tests. The final study had ten completed deliveries and ten exported historical facts at watermark ten. P9-ISSUE-001 was resolved with standalone Python, and P9-OBS-008 was resolved by documenting the correct health prefix.

**Phase 9 progress is 9 of 10 checkpoints (90%).** Overall completed phase count remains 9 of 11 (81.82%). P9-CLOSURE-001 completes the independent documentation review portion of checkpoint 10. Final Phase 9 closure awaits the student's verification of the local commit and GitHub synchronization.


## Phase 10 scope and authorship boundary

Phase 10 has not started. Remaining submission items include the final academic report and portfolio, separately revised editable implementation diagrams, planning artifacts, selected AI evidence, AI declaration, presentation, individual evaluation and Teams backup. Instructor feedback and unavailable original materials remain unverified.

The student will independently prepare and write the final academic report and submission portfolio. AI assistance is restricted to software development, technical documentation, verification records and retrieval of existing technical evidence when explicitly requested. The final report, portfolio narrative, individual evaluation and personal reflections are outside AI drafting and assembly scope. Preserve existing development documentation as supporting evidence for the student's independent work. The student approved preserving the original assignment diagrams and preparing a separate editable implementation architecture diagram during Phase 10.
