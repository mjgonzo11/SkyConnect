# SkyConnect architecture proposal and decision log

Status as of 2026-12-03 — initial proposal and documentation framework accepted by the project owner. The approval record below lists the explicitly approved approaches. Endpoint details, implementation choices, and phase acceptance criteria remain recommendations. Assignment 2 supplies requirement wording and workflow diagrams. Assignment 3 §§3–9 supplies the architecture baseline.

## Owner approval record

The project owner approved these approaches in the Phase 0 review prompt recorded in [the development log](AI_DEVELOPMENT_LOG.md).

- AD-01 — thin and thick clients. Validate and commit transactions synchronously, then distribute events asynchronously.
- AD-02 — simulate hybrid cloud locally. Keep the pilot free of cloud-provider-specific services.
- AD-03 — use relational OLTP for SkyConnect operational data and a separate Offline Data Store for historical analytics.
- AD-04 — integrate through APIs with separately simulated airline systems. Booking, ticketing and inventory remain owned by those systems.
- Crew scheduling — demonstrate fictional rest and qualification rules only.

The owner accepted the initial proposal and documentation framework. The detailed coverage recommendations, Phase 1 scope and Phase 1 acceptance criteria are presented for review. Phase 1 development requires explicit approval.

### Phase 1 foundation record

The owner approved Phase 1 and specified its implementation and acceptance in P1-FOUNDATION-001. This increment delivers the private API and storage foundation. The earlier proposed identity, audit, public edge and legacy simulator remain planned architecture work. The owner reaffirmed that the complete prototype must demonstrate all three major workflows.

The implementation uses one versioned SQL schema per SQLite file and explicit initialization through a CLI. A startup migration was considered. An explicit command lets operators distinguish an uninitialized database from a healthy service and keeps health checks read-only. Fixture inserts use stable keys and preserve changes to existing rows. SQLite PKs, FKs, checks and partial unique indexes cover row-level integrity and active assignment uniqueness. Cross-row overlap and rest checks require later domain services. Booking, ticketing and inventory tables remain outside both SkyConnect schemas.

### Phase 2 client-server record

The owner approved this increment in P2-CLIENT-SERVER-001. The public passenger edge and private application run as separate loopback processes. The public edge forwards only the passenger flight API. Staff pages and the Tkinter operations client use the private API directly. The server applies role permissions and scopes the crew schedule to the signed-in crew member. The gate workspace covers Miami flights at this stage. Only the private backend reads SQLite, and this increment uses the existing Phase 1 schemas.

The implementation uses shared HTML/CSS/JavaScript and a Python/Tkinter desktop as approved. A web-only operations client would omit the explicitly requested desktop. The desktop keeps a session-local copy for search, sort and counts, and labels the displayed data as last retrieved when refresh fails. Durable offline storage and reconciliation stay in a later phase.

Demo account setup uses generated passwords with salted scrypt hashes in an ignored local config file. One private server process maintains expiring server-side sessions using HttpOnly, SameSite cookies. A persisted identity and session schema would add schema work to a read-only demonstration. This local design loses sessions at restart and relies on loopback HTTP. TLS, production identity, persistent sessions, detailed gate-assignment scopes, and audit trails remain future work. This decision avoids changes to Phase 1 SQLite schemas and keeps demo passwords out of version control.

The P2-STUDENT-VERIFY-001 review corroborated the existing client/API boundaries and observed passenger recovery after a manual backend restart and desktop retention in memory. Gate and Operations currently share the passenger flight projection. Richer role-specific fields remain future work. Desktop responsiveness during HTTP timeouts is a potential improvement, with no confirmed defect from the student review.

### Phase 3 SC-126913 status management

P3-FLIGHT-STATUS-001 authorizes manual and simulated feed commands, refresh and transactional event preparation. Operational v2 adds nullable confirmation and observation timestamps, an audit table with source-scoped request receipts, and a pending outbox. A single SQLite immediate transaction validates the current version and records the new state, audit and outbox together. Receipt lookup precedes stale checks so a retry after restart returns the original result. Cross-source ordering uses the shared flight version and a strictly increasing UTC observation timestamp. Historical v1 is unchanged. The CLI migrates in place under a write lock. Existing timestamps remain null until a confirmed Phase 3 command.

Implementation choices were a source-scoped UUID receipt and optimistic concurrency instead of last-write-wins, and configurable HTTP polling instead of introducing an event consumer early. The public flight view exposes confirmation time alongside public status data. Only the operations projection includes the write identifier and version. The external simulator is a separate CLI process with a local bearer credential. It uses no database connection. Feed credential management and session storage remain classroom-grade. Full event delivery and notification retry remain Phase 6 work. Audit expansion remains Phase 8 work.

The classroom transition set and exact timestamp, reason and delay rules are documented in the README. The latest API retrieval indicates client connectivity. Confirmation time indicates when a write committed. This phase cannot infer an external feed outage independently of API availability and does not measure or guarantee production freshness.

### Phase 4 crew scheduling and issues

Independent student verification under P4-STUDENT-VERIFY-001 confirmed scoped role access, separate scheduling revisions, preserved assignment history, issue lifecycle, pending crew events and local restart persistence. Existing assignments retain stored duty intervals when delays change a proposed interval. Review that interaction during integration testing. An issue resolution records an administrative decision. Client retention remains temporary and requires an already populated window. The possible stale display after failed web logout is a source-review observation for Phase 8. See [open Phase 4 observations](PROJECT_PROGRESS.md).

P4-IMPLEMENT-001 authorizes the SC-145542 scheduler, concern reporting, and immediate prototype rest warnings. The private API evaluates and writes staffing. Operational v3 adds active membership, a slot qualification code, an independent per-flight scheduling revision, issue history, mutation receipts, audit rows and a crew outbox. Existing Phase 3 data and historical schema v1 are preserved. A flight status change advances the scheduling revision because a delay can change the proposed duty interval. Crew operations leave the flight status version intact.

The engine uses UTC half-open duty intervals. Duty starts one hour before scheduled or estimated departure and ends 20 minutes after the projected arrival based on scheduled block time. Exactly adjacent duties form one continuous period. Positive gaps require the configured minimum rest. The default demo limits are 10 hours of rest and 12 hours of continuous duty. Duty blocks and active assignments are merged for duration and workload so duplicated time does not count twice. A proposed assignment may not overlap a prior commitment. Rank eligible crew by unique committed duty during the preceding seven days, then by crew ID. Process captain, first officer and cabin slots in slot-number/ID order and re-evaluate against any earlier assignments in the transaction. The greedy algorithm does not optimize a fleet-wide roster.

SQLite immediate write transactions serialize authoritative eligibility checks. An auto operation can commit a partial result with assignments and deduplicated shortage issues. Review of existing active assignments reports rest or duty warnings without altering them. Manual rejection records a replayable 409 receipt but no staffing, audit or event change. Accepted mutations and issues record audits and pending events atomically. Issue states progress from open to acknowledged or resolved, or from acknowledged to resolved. Shortages resolve automatically when the slot is filled. The crew endpoint derives the reporting identity from the session and requires an active assignment for the slot.

A separate `crew_outbox_events` table avoids changing the flight outbox's foreign keys and uniqueness semantics. Phase 6 can consume both tables with a source-qualified event ID and a delivery ledger. Crew schedule polling surfaces current state and warnings. Dispatch, retries, and asynchronous notifications remain deferred. The configurable rules and fixtures are fictional and are not regulatory determinations.

P3-STUDENT-VERIFY-001 corroborated the migration, transactional writes, role-scoped reads and local restart durability in the current prototype. The review covered the listed source files and was not a comprehensive security audit. SQLite write concurrency is limited. Staff sessions are in memory and shared within a browser session. Retained rows are temporary. The feed key and transition rules are for a fictional local demo. The audit records lack tamper-resistant storage and the outbox supports pending events only. Phase 6 owns distribution, retries and notifications. Phase 8 should review audit hardening and the possible staff web logout failure that could leave rows visible. Production cloud deployment, automatic failover and geographic redundancy remain undemonstrated.

### Phase 5 Gate and legacy integration

The owner approved P5-IMPLEMENT-001 for SC-145753 and the reservation and inventory portion of SC-161845. The legacy FastAPI process owns a dedicated v1 SQLite database and a separate initialization CLI. SkyConnect owns operational v3 and historical v1. This phase reads existing operational status, gate assignments and aggregate staffing and introduces no migration to either SkyConnect store. A stable flight instance ID identifies overlaps between systems. Matching itinerary segments use SkyConnect operating data and clearly label unmatched legacy schedules and unavailable operating status.

An authenticated, read-only fixed-loopback adapter validates response types, identifiers and totals before exposing minimal results to Gate. It bounds socket time and response size and makes no retries. The adapter performs no network call inside an operational transaction. The alternatives of a copied booking dataset or direct SQL integration were rejected because either would blur reservation ownership or create stale or duplicated private data. A booking lookup uses an HTTP POST body to keep its reference out of normal request URLs. No passenger record is copied into SkyConnect or returned in the Gate page.

The default 45-minute connection policy compares arrival at the connecting airport with onward departure. It uses scheduled values where applicable, available authoritative estimates, and an uncertain result for a delayed inbound with missing arrival estimate. Cancelled travel is potentially missed. These are fictional operational aids with no production SLA or connection guarantees. Operational detail remains independent of legacy availability. Lookup failures and sold-out/no-connection responses are separate UI states. Phase 5 introduced no dispatch, notifications, mutations to legacy reservations, or production network isolation.

The Phase 5 regression rerun exposed a Phase 3 manual command failure when consecutive writes used an identical clock tick. Manual commands now rely on their expected version for ordering and preserve a non-decreasing observation timestamp. The external feed retains strict timestamp ordering and the existing version check. This compatibility correction preserves the previously verified transition contract and requires no migration.

Independent student verification corroborated the scoped Gate and legacy boundaries, dynamic operational overlay, and application-level isolation during a local outage and manual restart. Preserve the following observations for later review.

| ID | Observation |
| --- | --- |
| P5-OBS-001 | Malformed anonymous itinerary input can return 422 before handler authorization. Valid anonymous input returned 401, and the Gate check occurs before legacy retrieval. Review ordering in Phase 8. |
| P5-OBS-002 | The configured HTTP transport timeout may not be a strict end-to-end request deadline. |
| P5-OBS-003 | The fictional connection policy provides a classroom assessment and no actual airline connection guarantee. |
| P5-OBS-004 | Gate staffing reports assigned slots. Crew rest compliance needs separate validation. |
| P5-OBS-005 | Some legacy error responses omit explicit `Cache-Control: no-store`. Revisit in Phase 8. |
| P5-OBS-006 | Legacy readiness checks schema version, bookings and credential availability. It does not check every table. |
| P5-OBS-007 | Shared Python database helpers and validation contracts create code-level coupling across independently running services. |

### Phase 6 persistent event bus and in-app notifications

P6-IMPLEMENT-001 approves decisions D1–D5. The operational SQLite v4 store hosts the bus. The API, public edge, legacy reservations and dispatcher run as separate processes. The dispatcher needs the operational database only. Historical and legacy SQLite stay v1. This is a database-backed prototype with no production distribution SLA. Phase 7 owns historical export and analytics. Phase 8 owns comprehensive security and resilience hardening.

| Producer | Identity, order and original payload | Notification audiences |
| --- | --- | --- |
| Flight outbox | `flight:<id>` uses the original row ID. Stream is producer plus flight ID, ordered by `aggregate_version`. The outbox row links uniquely to flight audit and carries status, estimated departure, confirmation and occurrence times. | Public Passenger, Gate, Operations and crew assigned at commit. |
| Crew assignment creation/change | `crew:<id>` uses the original crew outbox row ID. Order is producer plus flight ID and crew outbox ID. Each row links uniquely to crew audit. Assignment payload carries slot, crew and duty interval, with removed crew in audit before-state. Scheduling revision governs producer writes and is not an outbox sequence. | Operations and crew assigned or removed by the event. |
| Crew rest violation, concerns and staffing shortages | The same crew stream. Issue payload carries issue, slot, kind, optional crew and state. Rest and concern events identify the relevant crew. `no_eligible_crew` identifies a shortage. | Operations and relevant crew for rest and concerns. Operations only for shortages. |
| Crew issue acknowledgement and resolution | The same crew stream. The committed review payload includes issue kind, optional crew and state. | Operations and the relevant crew member where present. |

The additive v4 migration keeps both outbox CHECK constraints and existing rows unchanged. `flight_event_crew` snapshots active crew through an outbox trigger within new flight transactions. The trigger writes recipient metadata only. Older flight events without a snapshot omit private crew notifications. Crew recipient routing uses committed payload and audit metadata. No current-assignment lookup infers historical entitlement. The dispatcher validates and normalizes a minimal payload in `bus_events`. Invalid or unsupported events retain a source-qualified identifier and sanitized validation error for disposition. Source payloads stay in their existing outboxes.

Publication stores the bus event and its consumer row atomically. Delivery starts a short immediate write transaction, selects one eligible row and commits its notification effects and delivery completion together. A savepoint discards partial effects on a recoverable write failure before retry state is persisted. Process interruption rolls back uncommitted work. This permits at-least-once processing with idempotent effects. Unique event, consumer and audience/recipient keys protect concurrent workers and retries. The delivery table can register future consumers independently of operational write handlers.

Retry eligibility and failure classification persist. Known pending or retrying predecessors block later events within their own producer and flight stream. A dead letter releases that stream, while unrelated streams continue throughout. Explicit local replay of a transient dead letter preserves the event identity and lifetime attempt count. Replayed historical notices may be created after newer ones. Feed retrieval sorts occurrence time and notification ID, and current operating views remain authoritative. There is no global order across producers, no exactly-once distributed guarantee and no automatic failover claim.

The API projects explicit titles and messages from validated events. It excludes raw audit, crew identities, rest details for non-crew recipients, and reservation information. Passenger is anonymous, Crew is self-scoped, and Gate and Operations have role feeds. Read state is per authenticated username. Browser and Tkinter clients poll via their existing request architecture. An optional masked demo-account setup mode avoids printing student verification credentials.

P6-STUDENT-VERIFY-001 independently corroborated at-least-once delivery with idempotent notification effects in the local prototype. Initial and final SQLite results, UI behavior and the scoped source review are in the testing log. No blocking Phase 6 defect was identified. Keep the following observations open.

| ID | Observation |
| --- | --- |
| P6-OBS-001 | Ordering is scoped to producer and flight. There is no cross-producer total order. |
| P6-OBS-002 | Dead-lettering releases the stream. An older event can replay after newer ones complete. |
| P6-OBS-003 | SQLite event persistence provides local durability. Distributed high availability remains outside scope. |
| P6-OBS-004 | Failed-event inspection returns at most 100 records. |
| P6-OBS-005 | Notification retrieval is capped at 100 records and has no pagination. |
| P6-OBS-006 | Flight notices communicate status and omit estimated departure. |
| P6-OBS-007 | Some malformed crew payloads can lack a valid recipient and produce an Operations-only notice. |
| P6-OBS-008 | PowerShell displayed a possible middle-dot encoding issue. Browser rendering of that message was unverified. |
| P6-OBS-009 | Concurrency tests used two local dispatcher instances in threads. Multi-server workers remain unverified. |
| P6-OBS-010 | Interrupted delivery was a simulated Python interruption. Physical power failure was untested. |
| P6-OBS-011 | Retry exhaustion used two attempts and a deterministic clock. The default five attempts were reviewed in source. |
| P6-OBS-012 | Masked password input was mocked in tests. This did not reproduce the student's PowerShell problem (P6-ISSUE-001). |

During Phase 6 the student again observed that changed departure estimates do not recalculate confirmed crew duty intervals. Carry this into Phase 9 integration review. Earlier observations remain open.

### Phase 7 historical store, ETL and Operations analytics

The owner approved P7-IMPLEMENT-001 decisions D1–D8 for SC-145932 and supporting descriptive SC-126913, SC-145542 and SC-145221 analysis. The completed Assignment 3 architecture report was unavailable during Phase 7 planning. This phase uses the approved architecture decision log and requirements traceability matrix as its baseline.

Operational v5 adds `event_export_sequence` with SQLite AUTOINCREMENT, unique bus event identity and a publication trigger. Backfill sorts publication timestamp, producer, original producer ID and event ID. That deterministic order is an export order. It carries no reconstructed delivery-order guarantee. Existing rules for notification ordering, retries and replay are unchanged. Historical v2 extends `historical_events`, `daily_metrics` and `export_runs` and adds `historical_rejections`. Legacy remains v1.

The independent ETL process reads the immutable bus instead of resampling live operational state or polling mutable notification delivery counters. A historical immediate transaction serializes local exporters and revalidates the watermark. A bounded, read-only operational snapshot captures the upper sequence and supplies at most 5,000 rows. The source connection closes before historical writes. Memory is bounded by row count, and there is no separate per-payload byte cap. Facts, disposition records, affected Miami daily aggregates, successful status and watermark commit together. A failure rolls back the batch, then records a controlled failure in a separate transaction when historical storage is writable. Interrupted work needs no durable running claim. Older abandoned running rows are closed when a transaction can record that outcome.

Historical v1 rows retain their original values. Missing analytical attributes remain null and are excluded. Daily aggregates retain legacy values separately from sequenced results. Positive successful v1 watermarks and conflicting IDs or sequences cause an explicit integrity failure, since a safe mapping to the v5 sequence cannot be inferred.

Reports read the historical snapshot only for actual metrics. The optional operational coverage query labels pending publication and export separately and returns unknown on source failure. The existing combined readiness route still checks both stores for compatibility. The operational readiness route depends on the operational store only. Role authorization is enforced by the private API. The existing desktop receives explicit aggregate fields and exports the displayed CSV snapshot to a user-selected path.

The worker uses one successful bounded export per latest due Miami period, independently of manual runs. The historical worker and dashboard add no dependency to business transactions or notification dispatch. Metrics use event-occurrence dates. Distinct flights are deduplicated across the requested range. The report excludes personal data, operational free text, raw payloads, mutable delivery statistics and unsupported production measures. Comprehensive resilience stays Phase 8 work, and crew duty interval integration stays Phase 9 work.

P7-STUDENT-VERIFY-001 corroborates the separate OLTP and Offline Data Store, read-only bounded bus extraction, persistent sequence and watermark, atomic fact/disposition/metric updates, Operations-only reporting and CSV, Miami occurrence dates and separate readiness checks. Observed recovery establishes local fault isolation. The prototype has no predictive analytics, distributed warehouse, production cloud availability or geographic failover evidence.

| ID | Student observation or source review |
| --- | --- |
| P7-OBS-001 | Deterministic export sequence can differ from event occurrence order. |
| P7-OBS-002 | Incomplete v1 facts remain preserved and excluded from supported metrics. |
| P7-OBS-003 | Operational and historical migrations commit separately. |
| P7-OBS-004 | The daily table scrolls horizontally to show all metrics. |
| P7-OBS-005 | Selected-event bars have no numerical axes. |
| P7-OBS-006 | A successful no-op export refreshes the last successful export timestamp. |
| P7-OBS-007 | Historical reporting is restricted to an inclusive date range of 1–90 days. |
| P7-OBS-008 | Full-system readiness and operational readiness are evaluated separately, allowing operational services to remain available during historical database outages. |
| P7-OBS-009 | PowerShell displayed incorrectly decoded Unicode punctuation. The underlying source encoding and actual client rendering were not conclusively established as defective. |
| P7-OBS-010 | A successful nightly reporting period processes one bounded batch. Remaining backlog requires manual export or a subsequent scheduled period. See P7-OBS-020. |
| P7-OBS-011 | Unavailable metrics display dashes. Source review confirmed that CSV requires a retrieved snapshot matching the selected dates. |
| P7-OBS-012 | Accepted and rejected events both contribute to advancing the successful watermark. |
| P7-OBS-013 | Incompatible legacy records fail explicitly and require reconciliation. |
| P7-OBS-014 | Concurrency was verified with two local threads. Distributed coordination was outside the test. |
| P7-OBS-015 | Events published after extraction wait for the next batch. |
| P7-OBS-016 | Reporting groups by Miami event occurrence date. |
| P7-OBS-017 | Late arrivals update their historical occurrence date. |
| P7-OBS-018 | The period distinct count deduplicates flights across dates. |
| P7-OBS-019 | A successful nightly period is skipped on subsequent checks, even when new events arrive. |
| P7-OBS-020 | Each nightly run is bounded. Manual export or a later period can drain the remaining backlog. See P7-OBS-010. |
| P7-OBS-021 | Coverage and historical metrics use separate snapshots and can temporarily differ under concurrent activity. |
| P7-OBS-022 | Failed refresh retains the previously retrieved historical snapshot. |
| P7-OBS-023 | A matching cached range can still be exported after refresh failure. CSV does not carry freshness metadata. |
| P7-OBS-024 | Failure metadata is best effort when the historical database cannot be written. |
| P7-OBS-025 | Extraction checks each flight's origin or destination for Miami scope. |
| P7-OBS-026 | Desktop and API share metric and CSV definitions, creating minor module coupling. |

Prior unresolved observations remain open, including the effect of flight delays on previously confirmed crew duty intervals for Phase 9 review.

## 1. Proposed application architecture

Use a modular FastAPI backend with server-owned operational rules. Simulate the three deployment environments on loopback using distinct HTTP processes. The private backend owns the databases and event bus. A public FastAPI edge serves the passenger pages and proxies only allowlisted passenger routes to the private backend. Crew and gate agents use thin, server-rendered web screens via the private entry point. The operations thick client is a small Python desktop app with local filtering, a timestamped SQLite snapshot, and an offline draft queue. Every draft requires server validation before it can change operational data.

Serve operational reads from the OLTP database. A change commits the domain update, audit row, and event outbox entry together. A separate worker dispatches committed events to registered consumers. For browser updates, use server-sent events (SSE) as invalidation signals and refetch authorized data on connect, reconnect, and change. Keep the passenger feed restricted to published flight fields. The desktop client can refresh by polling.

The simulated on-premises FastAPI service owns fixture APIs for reservations, seats, connections, ticketing, aircraft messaging, and maintenance. The private backend's integration gateway calls it over authenticated HTTP. A separate notification sink and a scoped API client demonstrate outbound and inbound external integration. External applications and the public edge have no database access.

## 2. Recommended repository structure

```text
/
  AI_DEVELOPMENT_LOG.md
  ARCHITECTURE_DECISIONS.md
  TESTING_LOG.md
  REQUIREMENTS_TRACEABILITY.md
  PROJECT_PROGRESS.md
  README.md                      # Setup, demo and recovery instructions
  pyproject.toml
  skyconnect/
    private_api/                 # FastAPI routes and authorization
    operations/                  # Flights, crew and gate domain services
    integrations/                # Gateway and typed HTTP adapters
    events/                      # Outbox, dispatcher and consumers
    data/                        # SQLite repositories and migrations
    reporting/                   # Nightly export and reports
  clients/
    public_web/                  # Passenger edge and HTML/CSS/JS
    staff_web/                   # Private thin client assets
    operations_desktop/          # Python desktop UI and local cache
  simulators/                    # On-premises APIs and external sink
  tests/{unit,integration,contract,acceptance}/
  fixtures/                      # Fictional Miami demo inputs
  var/                           # Ignored runtime databases and logs
```

Only the five root project logs exist in this proposal phase.

## 3. Proposed database schema

| Store and table | Key fields and constraints |
| --- | --- |
| OLTP `users`, `roles`, `user_roles`, `sessions` | User ID, unique login, password hash, active flag, role membership, hashed session token, expiry and revocation. Service principals use scoped credentials. |
| OLTP `airports`, `gates`, `flights` | IATA code, gate code unique per airport, immutable flight-instance ID, flight number, origin/destination, scheduled and estimated times, status, published reason, version. Index hub/date and flight number. |
| OLTP `gate_assignments` | Flight and gate FKs, occupancy interval, active flag, version. At most one active assignment per flight. Validate overlapping active intervals for each gate in the write transaction. |
| OLTP `crew_members`, `crew_qualifications`, `crew_availability`, `crew_duty_blocks` | Crew/user link, role and qualification codes, availability windows and duty history. Use entered duty blocks and active assignments to evaluate rest. |
| OLTP `crew_slots`, `crew_assignments`, `scheduling_runs`, `crew_alerts` | Flight role slots, crew FK, duty interval, active assignment, rule-set version, decision and reason. Unique active assignment per slot. Validate qualifications, overlap, availability and rest inside the transaction. |
| OLTP `integration_receipts`, `notification_deliveries` | Unique source/message key and request hash for inbound deduplication. Unique event/recipient/channel delivery key, attempt count, status and next retry. Use opaque fixture recipient references. |
| OLTP `audit_log`, `outbox_events`, `event_deliveries` | Audit ID, actor, action, result, target, UTC time, reason, sanitized before/after values and correlation ID. Outbox has unique event ID and aggregate version reference. Per-consumer delivery key is unique on event ID and consumer name. Track attempts, lease expiry, errors and terminal state. |
| OLTP `reconciliation_requests` | Unique client draft ID, submitting user, target, base version, intended change, review status, reviewer and reason. |
| Offline Data Store `historical_events`, `daily_metrics`, `export_runs` | Deduplicated operational facts by event ID, aggregate metrics by hub/date/metric and export run watermark/status. Separate SQLite file with read-only reporting connections. |
| Desktop cache `snapshots`, `drafts` | Minimal operations fields, last sync, source version, owning user and draft ID. Show snapshot age. Expire access locally and clear cached access on sign-out. Drafts require reauthentication and authorized review on upload. |

Use SQLite foreign keys, short write transactions, WAL, UTC timestamps and explicit Miami-local date conversion using an IANA timezone. Serialize check-and-write operations to prevent concurrent gate or crew overlaps and use expected versions to reject stale writes. Export sanitized facts nightly from a consistent OLTP snapshot using a committed sequence watermark. Commit facts, aggregates and watermark together in the historical database so reruns are safe.

## 4. Application components

| Component | Responsibility |
| --- | --- |
| Passenger, crew and gate thin clients | Render server-provided views. Passengers see published times and gates. Crew see their own schedules. Gate agents see assigned-flight details, available seats, connections and permitted reservation fields. |
| Operations desktop | Filter the flight board locally, show a last-known snapshot during outages, and capture draft changes for reconciliation. |
| Gateway and identity | Validate authentication, role, airport and record scope on every request. Use expiring sessions, password hashing, CSRF protection for browser writes, and scoped service credentials. |
| Flight operations | Validate flight identity, status transitions and update source. Keep the last confirmed flight state when an update fails. |
| Crew scheduling | Automatically fill eligible slots using deterministic selection, or flag gaps for dispatch. Provide current schedule and availability views to authorized roles. Re-evaluate affected assignments on disruptions. Authorized manual substitutions use the same constraints and record reasons. |
| Gate management | Serve gate flights and assign gates through authorized workflows. Compose legacy seat, connection and reservation views with source timestamps. Mark failed lookups unavailable and preserve independently available flight details. |
| Integration gateway | Own HTTP contracts, credentials, timeouts, service scopes and idempotency. Legacy APIs remain authoritative for reservations and inventory. |
| Event bus and notifications | Deliver asynchronously, isolate consumer failures, and simulate passenger notifications. Monitor delivery attempts and escalate terminal failures to operations. |
| Reporting, monitoring and audit | Export history, expose report freshness, and show readiness, integration failures, event backlog and oldest pending event. Store correlated, sanitized audit records with no ordinary update/delete API. |

## 5. Proposed API endpoints (historical Phase 0 design)

Paths below use the `/api/v1` prefix. Mutations carry expected versions where applicable and return 409 on conflict. Requests retried by service clients carry idempotency keys. Protected reads require authorization at both route and record level.

| Method and path | Caller and purpose |
| --- | --- |
| `POST /auth/login`, `POST /auth/logout`, `GET /auth/me` | Session lifecycle for signed-in users. |
| `GET /public/flights`, `GET /public/flights/{id}`, `GET /public/flight-stream` | Passenger-safe search, flight details and SSE. |
| `GET /ops/flights`, `GET /ops/flight-stream`, `PATCH /ops/flights/{id}/status` | Authorized staff reads and operations-controller updates. |
| `POST /ops/flights/{id}/crew-runs`, `GET /ops/crew-runs/{id}`, `PUT /ops/crew-slots/{id}/assignment` | Authorized dispatch/operations run, result and manual assignment. |
| `GET /crew/me/schedule`, `GET /ops/crew/availability` | Crew member's own schedule and dispatch/operations-scoped availability. |
| `GET /gate/flights/{id}/brief`, `GET /gate/flights/{id}/reservations` | Scoped gate agent views of flight, seats, connections and permitted reservation detail. |
| `PUT /ops/flights/{id}/gate` | Authorized operations gate assignment. |
| `POST /integrations/flight-updates`, `GET /integrations/flights/{id}` | Scoped operational inbound update and external read contract. |
| `POST /ops/reconciliations`, `GET /ops/reconciliations`, `POST /ops/reconciliations/{id}/review` | Upload a draft and approve or reject after reviewing conflicts. Approval reuses normal domain commands and validation. |
| `GET /ops/reports/daily`, `GET /ops/audit`, `GET /ops/monitoring` | Role-scoped historical reporting, audit and service health detail. |
| `GET /health/live`, `GET /health/ready` | Minimal process and critical dependency signals. |

The mock on-premises contract includes read endpoints for flight inventory, reservations, connections, ticketing, messages and maintenance. The external notification sink accepts idempotent delivery requests. Rebooking writes are an expansion candidate subject to scope approval.

## 6. Proposed event catalog

| Type | Producer | Consumers |
| --- | --- | --- |
| `flight.status_changed` | Flight operations after staff or integration update | Passenger and staff feeds, crew scheduler, gate coordination, notification consumer |
| `gate.assignment_changed` | Gate management | Passenger and staff feeds, notification consumer |
| `crew.availability_changed` | Crew scheduling service after authorized update | Scheduler, operations feed |
| `crew.assignment_changed` | Scheduler or authorized manual assignment workflow | Crew and operations views |
| `crew.scheduling_alert_raised` | Scheduler after committing an uncovered slot or conflict finding | Operations and dispatch |
| `notification.delivery_failed` | Notifications after terminal delivery failure | Operations monitoring |

The historical export reads committed event records in batches. Each event includes event ID, event type, schema version, producer, aggregate ID and version, occurrence and creation timestamps, correlation ID, and minimal JSON payload. Delivery is at least once with bounded retries, per-consumer duplicate detection, visible terminal failures, and replay using the original event ID. Order state projections by aggregate version so stale events cannot overwrite newer state. Use the event ID-derived key at the mock notification sink so a crash after sending can be retried safely.

## 7. Proposed development phases

Each phase starts with an AI prompt and requirement IDs. Record the proposed approach, files changed, tests and actual results, issues, follow-up prompts and outcomes, then update traceability and progress. Present significant changes for approval before implementation.

| Phase | Deliverable | Evidence required |
| --- | --- | --- |
| 0 | Architecture review and initial logs | Source cross-check and documentation verification |
| 1 | Private API, local environment boundaries, schema, fictional seed, sessions, roles and audit | Migration, authentication, permission and audit tests |
| 2 | Flight status, public client, outbox/event bus, notifications | Status-to-browser flow, rollback, reconnect, duplicate delivery and restart tests |
| 3 | Crew scheduling, crew views and manual assignments | Availability, qualification, rest and overlap rules, unfilled slots and concurrent-write tests |
| 4 | Gate agent workflow and legacy/external API contracts | Role and record scope, seat and connection reads, adapter timeouts and degraded views. Gate changes remained a proposal and are outside the implemented scope. |
| 5 | Thick client, historical reporting, monitoring and recovery | Offline/reconnect demo, replay, repeatable export, backup/restore and stale draft tests |
| 6 | Integrated Miami weather-disruption demo and course handoff | End-to-end acceptance, traceability review and repeatable setup instructions |

## 8. Testing strategy

- Use Pytest unit tests for flight transitions, crew eligibility and gate conflicts. Cover boundary times, Miami daylight-saving transitions and deterministic scheduling.
- Use temporary on-disk SQLite integration fixtures with multiple connections for lock and transaction tests. Verify atomic rollback, competing writes, foreign keys and a restart with pending deliveries.
- Test FastAPI and adapter contracts with invalid payloads, expired sessions, wrong roles, cross-record access, version conflicts, duplicate integration messages and HTTP dependency failures. Verify that public responses and logs omit private fields.
- Run an end-to-end demo with seeded fictional flights. Delay a flight, observe published flight state, alert dispatch if crew coverage fails, change the gate and view seat/connection data. Disconnect services, observe freshness and degraded modes, and review conflicting desktop drafts after reconnect.
- Proposed classroom target under local demo load is committed flight changes visible in a connected browser within two seconds. Assignment 2 provides no numeric target. Measure commit-to-visible latency and record actual timing, environment and test outcomes if the proposed target is approved.

## 9. Assumptions, limitations and approval points

- **Source coverage.** Assignment 2 defines exactly three requirements. Assignment 3 §9 summarizes 17 IDs, including those three, and §8 lists three additional IDs without definitions in either supplied assignment. Assignment 2 diagrams include confirmation, issue reporting, and gate-agent fulfillment workflows discussed in traceability. Their proposed deferral yields partial coverage of the core workflows.
- **Flight integration and confirmation.** Assignment 2 §1.2.1 depicts an external freshness check during the passenger read. The proposal uses ingest-time synchronization, a last-confirmed OLTP view and an explicit freshness warning when the feed is unavailable. Section 1.2.2 places alert confirmation before the update confirmation. Under the approved asynchronous design, the update confirms when the transaction commits and alert delivery is tracked separately.
- **Legacy inventory ownership.** Assignment 2 §3.2.2 depicts a seating-chart update after upgrade acceptance. The pilot proposal defers this write. If later approved, send it through the legacy inventory API and preserve legacy ownership.
- **Deployment fidelity.** Assignment 3 specifies PaaS, private network access, autoscaling, load balancing and geographically redundant infrastructure. The local model exercises logical boundaries, API authorization and basic recovery. Proposed demo transport is loopback HTTP with fictional data. Production TLS, encryption at rest, real network isolation and geographical failover require separate deployment work. Section 4 also mentions sensitive crew data in both private cloud and on-premises discussions. The proposal places SkyConnect scheduling data in private OLTP and leaves legacy-owned data in legacy APIs.
- **Event wording.** Section 3.2.2 mentions synchronous delivery in its risk discussion while describing asynchronous event distribution. Use synchronous validation and commit with asynchronous fan-out, consistent with §§5–7. An SSE notification means refetch the authoritative view.
- **Offline behavior.** The Offline Data Store is for nightly analytics. Desktop snapshots support restricted outage access and have their own storage. Reviewed drafts and a local backup/restore drill approximate the recovery workflow. Seat inventory is trusted only when confirmed by the legacy service.
- **Crew rules and demo data.** Use fictional minimum-rest and qualification rules, seeded availability and deterministic assignments for one Miami hub. The demo cannot establish regulatory compliance, production safety, fleet-wide optimization or scalability.
- **Course provenance.** The cover identifies CSC431 and the PDF contains a historical AI-use declaration for Assignment 3. The workspace name references ECE 612 and the current user prompt requires AI-assisted prototype work. Confirm the intended course label before preparing submission materials. Keep the declaration attached to its original assignment.

## Decision record

| Assignment decision | Prototype decision | Alternative considered, rationale and limitation | Requirement IDs |
| --- | --- | --- | --- |
| AD-01 Software architecture | Modular FastAPI, thin web clients, Python operations desktop and durable event bus | A synchronous-only server would simplify delivery and miss independent event processing. A separate broker would add local deployment overhead. A SQLite outbox gives restart recovery at pilot scale with one worker. | SC-126913, SC-145542, SC-145753 |
| AD-02 Cloud architecture | Separate local public edge, private API/worker and on-premises simulator | A single process would conceal HTTP deployment boundaries. Real PaaS would exceed the local simulation scope. Loopback processes make boundaries testable with limited infrastructure fidelity. | SC-133255, SC-161289, SC-145112 |
| AD-03 Database architecture | Separate operational and historical SQLite files with nightly export | One database would couple reports with daily writes. SQLite supports relational constraints and straightforward fixtures with limited concurrent write throughput. | SC-126881, SC-145542, SC-145221, SC-145932 |
| AD-04 Integration | Explicit private gateway and authenticated HTTP adapters | Direct database access would couple SkyConnect to legacy storage. Mock APIs preserve ownership with limited fidelity to undocumented airline contracts. | SC-161845, SC-161289, SC-145753 |
| AD-05 Recovery | Backup/restore drill, cache and reviewed drafts | Automatic replay of offline changes could overwrite newer decisions. Reviewing versioned drafts preserves accountability and adds an operations step. | SC-145454, SC-145112, SC-145547, SC-145476 |
| AD-06 Security | Authentication, server-side RBAC and resource scope, restricted audit, sanitized monitoring | Password-only access would omit authorization boundaries. Local hashed credentials and fictional records keep the demo self-contained. Transport and at-rest encryption are deployment gaps for explicit approval. | SC-133937, SC-133114, SC-133254, SC-133555 |


## Phase 8 security and resilience

Owner approval: P8-IMPLEMENT-001. Assessment and alternatives: P8-ASSESSMENT-001.

| Decision | Implemented approach and rationale | Scope limit and requirements |
| --- | --- | --- |
| P8-D1 | Browser workspace invalidates in-flight results using a generation counter, clears private views on logout or authorization loss, and keeps a per-tab sign-in requirement across reloads. It attempts the existing server revocation and reports the outcome. Desktop clears its HTTP cookie jar and closes sensitive windows. | In-memory server sessions and loopback cookies remain. SC-133937, SC-133254, AD-06. |
| P8-D2 | Shared HTTP response policy covers private and legacy API results and errors. Unsafe private requests reject mismatched browser Origin and cross-origin Fetch Metadata while preserving headerless desktop and machine clients. Logs use fixed outcomes and aggregate delivery states. Transactional audit remains in the operational store. | The loopback origin matches the request scheme and host. Deployment must enforce trusted hosts, TLS, protected logs and network boundaries. SC-133937, SC-133254, SC-133555, AD-04/06. |
| P8-D3 | Keep one in-memory reassignment draft in the loaded crew window. Reconnection refreshes authoritative state, then explicit reconciliation submits through the existing versioned, authorized endpoint. An uncertain submission keeps its original request UUID and payload. | The draft is lost at logout, closing the window or process exit. Drafts never update the confirmed board. A stale client cannot bypass eligibility or revision validation. SC-145454, SC-145547, SC-145476, AD-05. |
| P8-D4 | Test quiescent backup and fresh restore of operational, historical and separately owned legacy data using SQLite backup connections and a pending delivery. Use a documented paper fallback during complete outage. | No schema migration or distributed consistency guarantee. No continuously available dispatch, geographic failover or rollout staffing claim. SC-145112, SC-145476, SC-133255, SC-161447, AD-05. |

For deployment, Security should own the quarterly audit and restrict audit access and retention. Operations and Database Administration should own recovery drills and restore sign-off. Rollout leadership should assign staffed support and escalation responsibilities. These are proposed responsibilities. Production still requires TLS, Secure cookies, at-rest encryption, managed credentials, network isolation, protected audit retention, deployment recovery and availability objectives, and applicable cybersecurity and privacy verification.


### Phase 8 independent verification

P8-STUDENT-VERIFY-001 independently verified P8-D1 through P8-D4 within the approved local prototype scope. Live Crew and Gate sign-out checks and live desktop expiry complement the automated preserved-session reconciliation and disposable backup/restore exercise. No architectural change was made during verification. The student confirmed that restart invalidates the in-memory session independently of the unconfirmed browser revocation.

| Observation | Student finding |
| --- | --- |
| P8-OBS-001 | JavaScript browser tests use simulated DOM, network and session storage behavior. The notification panel is mocked. These tests do not replace live browser verification. |
| P8-OBS-002 | Captured logging tests verify selected sensitive values are absent. They do not establish exhaustive privacy protection or regulatory compliance. |
| P8-OBS-003 | HTTP protection middleware applies to paths beginning with /api/v1/. |
| P8-OBS-004 | Requests without browser-origin metadata remain supported for desktop and machine clients. Authentication and authorization remain necessary. |
| P8-OBS-005 | Generic exception responses and sanitized diagnostics reduce sensitive information exposure but may limit troubleshooting detail. |
| P8-OBS-006 | The legacy simulator imports shared protection middleware from the private API package. This introduces source-level coupling without changing runtime service separation or database ownership. |
| P8-OBS-007 | Cached candidate eligibility remains visible during an outage but must not be treated as authoritative. |
| P8-OBS-008 | Some desktop controls remain visually enabled during an outage. Application logic enforces submission restrictions. |
| P8-OBS-009 | Some crew scheduling warning text is horizontally clipped in the desktop interface. |
| P8-OBS-010 | Offline drafts are session-scoped. An API restart invalidates the session and clears the draft. Reconciliation across an API restart is not supported. |
| P8-OBS-011 | Preserved-session reconnection is simulated through refreshed board data and stale-state changes rather than a live network interruption. |
| P8-OBS-012 | The reconciliation confirmation dialog is mocked in the automated test. The test verifies prompt and submission logic rather than actual Tkinter interaction. |
| P8-OBS-013 | Retrying an uncertain submission preserves the exact approved request, allowing existing idempotency protection to prevent duplicate business changes. |
| P8-OBS-014 | The three SQLite databases are backed up separately. This does not establish distributed transactional consistency. |
| P8-OBS-015 | Restoration equality is verified for selected representative tables rather than every table. |
| P8-OBS-016 | Credentials and integration keys are provisioned separately following restoration. |
| P8-OBS-017 | Recovery is demonstrated through isolated automated fixtures rather than an actual infrastructure failure. |
| P8-OBS-018 | The paper-based operational fallback is documented but has not been independently rehearsed. |


### Phase 9 confirmed and proposed crew duty

P9-CORRECTION-001 authorizes a read-time projection for SC-145542 and prototype SC-145221 warnings. Operations reuses candidate evaluation for confirmed assignees when the proposed interval differs from stored duty. The authorized Crew schedule evaluates only that member's assigned slots and returns proposed duty and reasons. Confirmed warnings and issue lifecycle remain intact. Operations separates coverage, confirmed intervals and proposed review. The Crew view labels shared reasons once. A persistent issue or automatic reassignment would exceed the approved scope. Warnings clear when revised eligibility is restored. No schema, trigger, event or service changed.


### Phase 9 checkpoint 5 student acceptance

P9-STUDENT-VERIFY-001 independently accepted the revised duty warning design. The student verified preserved confirmed duty, unchanged staffing, no writes on refresh and clearance after a compatible estimate. The existing Rowan account verified the negative privacy case live. Positive affected-user display and ownership remain automated-test evidence.

| Observation | Disposition |
| --- | --- |
| P9-OBS-001 | Existing desktop text clipping remains an accepted usability limitation. |
| P9-OBS-002 | Closed. The student verified all three revised availability warnings and subsequent clearance in Operations. |
| P9-OBS-003 | Resolved by verification of the existing revision trigger. Independent stale-request testing is planned for checkpoint 8. |
| P9-OBS-004 | Accepted scope limitation. Revised eligibility warnings are evaluated when confirmed and proposed duty intervals differ. |
| P9-OBS-005 | Additional desktop columns and warnings can increase clipping. The revised warning was readable in the verified case. General formatting limitations remain. |
| P9-OBS-006 | Automated Crew authorization uses controlled account mappings and browser tests use simulated responses. Live negative privacy was verified. Positive affected-crew evidence remains automated. |

Confirmed duty requires explicit reconciliation. Dynamic warnings create no persistent issue, audit or event. Count verification covers the inspected tables and does not establish full row equality for every operational table. Real aviation regulatory compliance remains outside scope.


### Phase 9 Gate and legacy student acceptance

P9-STUDENT-VERIFY-002 verified the read-only Gate workflow and the runtime separation of the legacy simulator. The student confirmed that Gate operations remained available during a legacy outage and that inventory and connection reads recovered without restarting the private API. The exercise demonstrates local fault isolation. Staffing counts indicate assignment completeness.

**P9-OBS-007 · Accepted prototype limitation.** The fictional 45-minute connection policy reports insufficient information when applicable arrival information is unavailable. This remains true when the delayed departure estimate is later than the onward flight's scheduled departure. The workflow uses the revised departure estimate and leaves unavailable arrival information unspecified. Earlier sufficient, tight and missed classifications from the Phase 5 scheduled-flight exercise remain distinct from checkpoint 6 evidence. No correction was approved.


## Phase 9 verified prototype and classroom update criterion

The implemented architecture remains Client-Server, Event-Driven and API-Based Integration. In the local hybrid simulation, the Passenger edge, private API and legacy reservation simulator are loopback processes. Three thin browser workspaces and a Tk Operations desktop use these HTTP boundaries. The private API validates and commits operational changes and outbox rows synchronously. The dispatcher publishes and routes notices asynchronously. Clients poll. Reporting exports published events separately into the historical Offline Data Store. Operational OLTP, history and legacy are separate SQLite stores, versions 5/2/1. Gate uses read-only legacy HTTP APIs, and legacy retains ownership of booking and inventory.

**SC-126913 classroom criterion revision.** The original two-second proposal remains in the Phase 0 testing strategy. P9-STUDENT-VERIFY-003 records the student's approved six-second browser visibility target for a five-second default poll plus processing overhead. Source configuration allows 1–300 seconds and applies configurable refresh in the workspaces and notifications. One manually timed Passenger update was approximately 4.3 seconds and met the revised classroom target. Assignment 2 gives no numeric requirement. The 500 ms sequential HTTP P95 reference and the browser target describe different measurements. No polling setting or implementation changed, and the measurement does not support a production guarantee.

**Phase 10 diagram scope approved in P9-CLOSURE-001.** Keep the original `SkyConnect_System_Architecture.drawio`, `SkyConnect_System_Architecture.pdf` and `SkyConnect_Cloud_Architecture (1).pdf` as submitted design artifacts. The system diagram depicts a generalized API gateway, operational gate-change events, booking/ticketing exchange and external payment, weather and airport systems. The cloud diagram depicts autoscaling, load balancers and application instances. A separate editable final-project diagram should label those production elements conceptual or deferred, show actual loopback processes and HTTP paths, distinguish committed outbox from asynchronous publication and polling, and depict sequence-based ETL to the separate historical store plus the separate legacy SQLite owner. In the prototype, gate assignments are displayed from seeded/current records and have no supported mutation workflow. No original diagram was changed and no new diagram was created.
